# Pi Zero 2 W Software Design

Status: initial design; implementation is gated on the hardware and protocol checks below. **Spec revision 3.0:** the Pi is not part of the Rev A board. This design now describes the optional Stage 6 add-on (storage access, board control, telemetry on expansion header `J11`) and the fallback controller path. Stage numbers below refer to the original roadmap: "Stage 1" storage work belongs to Stage 6, "Stage 2" controller work applies only if BlueRetro fails the Stage 2.0b gate, and "Stage 5" fan control moved to the RP2350B in Rev A.

## Scope and goals

The Pi Zero 2 W provides safe access to internal USB storage while the console is off (SFTP over its own Wi-Fi), Bluetooth controller input for the RP2350B, SWD flashing of the RP2350B, and system-level control/telemetry for the final board. The console's network connection comes from a real AX88772 adapter on the hub. Emulating the AX88772 from the Pi is an optional research track.

In Rev A, BlueRetro (ESP32) provides the controllers and the RP2350B controls the fan, so the Pi is only needed for file access while the Wii is off and remote management; see the spec's [Design Principles](../../docs/wii_mini_aio_spec.md#design-principles-build-vs-reuse).

The software is developed in the order required by the project roadmap: prove the independent Pi services in Stage 1, define and validate the Pi-to-RP2350B controller link during Stage 2, then add hardware-dependent services for Stage 5 integration. Stages 0, 3, and 4 are physical inspection and PCB milestones; software integration must not assume their signals or wiring until verified.

Console softmod, system-menu, and NAND operations are outside this software scope. They must not be automated by Pi services.

## Proposed service boundaries

| Component | Responsibility | First stage |
| --- | --- | --- |
| Network setup (research track) | Optional: USB Ethernet gadget emulating an AX88772 with routed/NAT forwarding to onboard Wi-Fi. The console baseline is a real AX88772 adapter on the hub, which needs no Pi software | 1 |
| Storage access | Mount the USB drive only in the approved mode; provide SFTP and optionally Samba; safely unmount before any USB role change | 1 |
| Controller bridge | Receive supported Bluetooth controller state and forward bounded, timestamped packets over SPI to the RP2350B | 2 |
| Board control | Read Wii power sense, request USB role changes, and operate remote power/reset outputs | 5 |
| Thermal control | Read TMP102, drive fan PWM, and report tachometer/temperature faults | 5 |
| Diagnostics | Expose service health and structured logs without requiring writable root storage | 1 |

Use separate, narrowly privileged `systemd` services where practical. Keep hardware access behind small interfaces so Stage 1 can be tested without the custom PCB. The storage-safety policy is model-agnostic; revision-specific pin and electrical mappings belong in hardware adapters and must only be enabled after verification. Configuration should be declarative, validated at startup, and stored separately from the read-only operating-system image.

## Safety and operating rules

- Treat the hardware USB-mux interlock as authoritative. Software may request a role change but must never assume it can override the interlock or that a request succeeded.
- Before a storage or USB-role transition, stop file sharing, sync, and cleanly unmount the drive. If unmount fails, refuse the transition and report the reason.
- Do not power on the Wii through software unless a fresh snapshot confirms the drive is unmounted and console USB mode is selected. Verify that the hardware interlock also prevents unsafe Wii power-on through the physical button while Pi storage is mounted.
- Default to a non-switching, non-actuating state when a signal is missing, invalid, or stale. Never toggle power/reset or switch USB roles as a recovery side effect.
- Keep the root filesystem read-only with a volatile overlay where supported. Persistent writes are limited to explicitly selected configuration, logs/diagnostics, and user storage.
- Require authenticated SSH/SFTP access. Do not expose Samba beyond the intended trusted network; document that network boundary before enabling it.
- Supervise each service with `systemd`; use bounded retries, explicit health reporting, and logs that remain useful after reboot.

## Staged implementation and exit gates

### Stage 1 — independent Pi networking and storage

1. Select and document the Raspberry Pi OS Lite image, kernel, and supported USB gadget configuration.
2. Bring up Wi-Fi and the USB Ethernet gadget as separate, observable functions; use routed/NAT connectivity for the first proof unless transparent layer-2 bridging is demonstrated to work with the Wi-Fi station and access point.
3. Configure the read-only root filesystem and verify that reboot and power loss do not corrupt the base image.
4. Validate USB-drive detection, filesystem support, safe mount/unmount, SFTP transfer, and optional Samba transfer through a standard hub.
5. Add service health checks and a recovery path that does not require writable root storage.

**Implemented core (host-tested only):** `storage_policy.py` contains model-agnostic fail-closed decisions, and `storage_coordinator.py` orders mode requests and drive operations through injected adapters. It does not configure Linux mounts or operate GPIO. The power-on authorization rule is not connected to a physical or software power-control adapter.

**Network proof support:** `tools/stage1_network.py` can preview or explicitly apply a NetworkManager shared-mode profile, which provides routed/NAT forwarding while retaining Wi-Fi as the Pi default route. The setup does not configure a USB gadget function and does not establish Wii compatibility.

**Exit gate:** the console sees a working network connection through the Pi, file transfers complete and verify correctly, and the Pi can reboot repeatedly with its root filesystem protected.

**Open compatibility check:** the specification calls for AX88772 emulation. Confirm that the Wii Mini's installed driver accepts a Pi USB-gadget implementation; a generic CDC-ECM/RNDIS gadget is not evidence of AX88772 compatibility. If it does not, choose a supported alternative before integrating this into the console. The Pi gadget must not be presented as compatible until tested on the target Wii.

### Stage 2 — Bluetooth-to-SPI controller bridge

1. Define the SPI electrical mapping, voltage levels, bus ownership, chip-select behavior, and reset/recovery behavior with the RP2350B firmware.
2. Specify a versioned packet format with sequence number, timestamp, port/slot, button state, stick/trigger values, and validity flags.
3. Implement Bluetooth pairing/input separately from SPI transport; reject malformed or stale state and bound queue depth so old controller input cannot accumulate.
4. Measure end-to-end latency and packet loss on a bench setup; confirm Joybus timing remains the RP2350B firmware's responsibility.

**Implemented software contract:** `controller_protocol.py` defines a 28-byte v1 frame with CRC-16/CCITT, sequence, monotonic timestamp, four controller ports, connection flag, 16-bit buttons, four signed axes, and two unsigned triggers. `controller_input.py` uses SDL's common GameController mapping for recognized Bluetooth HID pads, and `controller_bridge.py` sends the latest state for all four ports over SPI. Devices not mapped by SDL need an SDL mapping database entry. The RP2350 C code decodes the same frame, maps each port to the standard 8-byte GameCube report, and includes a Pico SDK Joybus PIO emulator using four independent state machines/data lines. Host tests validate port decoding and response bit packing, not signal timing. A separate SPI link-probe and HSTX color-bar target are included; AVE capture/genlock remains open.

**Hardware gates:** the Pico 2 GPIO0–3 SPI and GPIO8–11 Joybus defaults are provisional bench assignments. The proposed four-port hardware plan routes RP2350B GPIO28–31 through a 24-circuit FFC-2 to Wii Mini ports 1–4; Ports 1 and 4 have documented test pads, while Ports 2 and 3 require board-specific GPU-adjacent pad identification and continuity verification before a QSB or PCB can be built. Validate all four pin mappings, voltage levels, pull-up/open-drain behavior, SPI framing/recovery, Joybus timing, and command compatibility with a logic analyzer.

**Exit gate:** packet format and pinout are agreed with firmware, controller state is stable over SPI, and measured latency/loss meet targets that are set before implementation.

### Stage 5 — board integration and control

1. Add TMP102 temperature reads at the documented I2C address and a configurable, bounded fan curve with a safe full-speed response to sensor failure.
2. Read Wii power sense and make USB-role changes only when the hardware permits them; ensure storage is cleanly unmounted before requesting host mode.
3. Add guarded remote power/reset controls and test them only after the actual board pin mapping and electrical behavior are confirmed.
4. Add tachometer monitoring, USB hub reset, and SWD/OpenOCD support only after their wiring and operational requirements are validated.

**Exit gate:** integrated services pass power-on/off, missing-sensor, failed-unmount, stale-signal, and repeated USB-role-transition tests without unsafe switching or data loss.

## Interfaces to confirm before implementation

| Interface | In the specification | Still to confirm |
| --- | --- | --- |
| Pi USB network | USB gadget intended to emulate AX88772; routed/NAT Wi-Fi forwarding is the first test path | Wii driver compatibility, gadget descriptors/kernel support, addressing, and any transparent-bridge support |
| Internal USB drive | USB mux selects console or Pi access; Pi provides SFTP/Samba | Pi USB host/device wiring and role sequence; filesystem and mount policy; protection against physical Wii power-on while a mounted drive is connected to the Pi |
| Pi ↔ RP2350B | Pi SPI0 master (BCM 8–11) in mode 3 at 1 MHz, one 28-byte v1 frame per chip-select | Exact Pi-to-Pico header wiring and voltage confirmation; Pico 2 bench GPIO0–3 differ from final-board RP2350B GPIO32–35; SPI error recovery and real-time latency measurement |
| Power/reset | Pi GPIO5/6 drive optocoupler inputs; GPIO17 `PI_USB_MODE_REQ` also blocks the physical power button | Confirmed Pi header mapping, polarity, pulse duration, and safe behavior |
| Thermal/fan | TMP102 at I2C address `0x48`; tach GPIO23; PWM GPIO18 through an inverting open-drain stage (the adapter must invert duty; released GPIO = full speed) | Pi header mapping, sensor placement, fan curve thresholds, tach units and fault thresholds |
| USB hub/mux | Hub reset on GPIO27; request on GPIO17; readback of `USB_MUX_SEL` on GPIO16 and `WII_OFF_N` on GPIO22 (sources for `pi_host_mode` and `wii_off`) | Electrical verification; dwc2 host/device role switching on the Pi Zero 2 W |

These are specification-level assignments, not verified board pin mappings. Freeze them against the schematic and the assembled hardware before enabling GPIO control.

## Verification strategy

- Unit tests: configuration validation, packet encode/decode, stale-data handling, fan-curve boundaries, and state-machine transitions.
- Service tests: clean start/stop, restart after failure, read-only-root operation, and useful diagnostics when hardware is absent.
- Bench tests: USB gadget recognition, Wi-Fi forwarding, storage integrity, SPI timing/latency, sensor failure behavior, and safe mux sequencing.
- Integration tests: repeat Stage 5 power and role transitions, verify no simultaneous host ownership, and confirm storage remains consistent after interruption.

Do not treat a successful generic gadget test, mocked GPIO test, or unit test as proof of compatibility with the Wii Mini or the final PCB.
