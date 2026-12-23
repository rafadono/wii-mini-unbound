# Project TODO

> **Status: Work in Progress (WIP).**
> The software bridge supports four Bluetooth controllers and a proposed four-line Joybus map exists. Hardware remains in the design phase: there are no captured schematics, no PCB layout, and no verification on a real Wii Mini console. Do not fabricate or solder based solely on assignments in this repository.
>
> **Community contributions welcome:** Because official Nintendo schematics are not publicly available, high-resolution scale-referenced photos of different Wii Mini motherboard revisions (`RVO-CPU-01`, `RVO-CPU-10`, etc.), continuity measurements, KiCad help, and bench test reports are especially appreciated via issues or pull requests.

## Hardware blockers

- [ ] Inspect a real Wii Mini, record the motherboard revision (`RVO-CPU-01` or other), take dimensioned photos, and confirm connector orientations.
- [ ] Identify Joybus signals 1–4 on that revision. Ports 1 and 4 have documented pads; locate Ports 2 and 3 next to the GPU and verify every point with continuity testing. Do not assume coordinates from another revision are equivalent.
- [ ] Review the proposed map in [`hardware/qsb/joybus-four-port-map.csv`](hardware/qsb/joybus-four-port-map.csv): GPIO28–31 -> ports 1–4; FFC-2 -> pins 13, 21, 22, and 14. Confirm there are no conflicts with the RP2350B, the flex cable, or other signals.
- [ ] Select a 24-circuit FFC-2 connector, contact orientation, mating flex cable, and matching KiCad footprint; verify the updated `J7` placeholder in [`hardware/main-pcb/bom.csv`](hardware/main-pcb/bom.csv) once the MPN is chosen.
- [ ] Capture the actual split QSB schematics and layouts (`QSB-Video` for `FFC-1` and `QSB-IO` for `FFC-2`, targeting `RVO-CPU-01` first) including all four Joybus routes, pull-ups, series resistors, ESD protection, grounds, and test points. `hardware/qsb/` currently contains documentation only.
- [ ] Fabricate test `QSB-Video` / `QSB-IO` boards first (after Stage 1–2 discrete-wire bench validation); measure continuity, shorts, USB 2.0 signal integrity on `FFC-2` (or evaluate a dedicated short twisted pair), logic levels, and open-drain behavior with a current-limited supply and logic analyzer before connecting them to a console.

## Main PCB and power

- [ ] Replace the KiCad placeholder sheets with complete schematics for power, RP2350B/HDMI/Joybus, USB/storage, and thermal control.
- [ ] Select MPNs, footprints, and values for every component; complete the BOM with passives, magnetics, and protection parts. Run ERC, 4-layer PCB layout, and DRC.
- [ ] Freeze the RP2350B pinout. [`firmware/rp2350/rp2350b-four-port.cmake`](firmware/rp2350/rp2350b-four-port.cmake) assigns GPIO28–31 to Joybus and GPIO32–35 to SPI, but does not define the SDK board, flash, reset, or the rest of the electrical configuration.
- [ ] Create and validate the final Pico SDK board profile and compile the firmware with Pico SDK 2.x; the profile has not been compiled in this environment.
- [ ] Calculate the simultaneous 12 V, 5.1 V, and 3.3 V power budget, losses, transients, and thermal margin; measure PD negotiation, ripple, startup, and inrush under real loads.
- [ ] Complete and test the USB hub/mux state table: host exclusion, role-switch sequence, reset, back-power protection, and fault response. Also confirm that the physical power button cannot trigger an unsafe transition.
- [ ] Confirm the supported Wii Mini revision and mechanical dimensions; verify alignment, connectors, cooling, HDMI clearance, fan fit, button access, and whether rear I/O ports fit on the main PCB or require a passive rear I/O daughterboard before ordering production PCBs.
- [ ] Record factory DVD drive screw boss coordinates and vertical clearances, and invite a community-designed PETG/ASA mounting bracket in [`hardware/mechanical/`](hardware/mechanical/README.md) (PCB carrier, rear I/O strain relief, flex guides, and Noctua 40 mm fan mount).

## Stage 1 — Raspberry Pi Zero 2 W

- [ ] Configure the USB network gadget and verify on a real Wii Mini that its driver recognizes the device and transfers data as an AX88772. Enumerating as CDC-ECM/RNDIS does not prove compatibility.
- [ ] Apply and test the USB-to-Wi-Fi routed/NAT configuration on a real Pi, including addressing, DHCP/routes, reconnection, and access from the Wii. Do not enable layer-2 bridging until both the Wi-Fi client and access point are verified to support it.
- [ ] Implement drive mount/unmount with real detection of mux state, USB mode, Wii power state, and disk state; fail closed if any signal is missing, stale, or contradictory.
- [ ] Add authenticated SFTP restricted to the user storage volume; evaluate Samba only if needed and keep it limited to a trusted network.
- [ ] Implement a read-only root filesystem with a volatile overlay and explicit persistent paths. Test reboots, power loss, logs, and update/rollback without corrupting the base image.
- [ ] Verify safe mounting, file integrity, SFTP transfers, service startup, and ARM container execution on a real Pi; the current preflight is diagnostic-only and NAT setup requires execution on the host.
- [ ] Test four simultaneous Bluetooth controllers, SDL mappings, disconnects, reconnects, stale state handling, and SPI latency on a real Pi.

## Stage 2 — Firmware, Joybus, and video

- [ ] Build all RP2350 targets with Pico SDK 2.x and verify the final pin, SPI, and flash configuration; passing host tests does not substitute for a Pico build.
- [ ] Capture SPI and all four Joybus lines on a logic analyzer: levels, pull-ups, timing, probe/origin/poll commands, independent responses, error recovery, packet loss, and latency.
- [ ] Test each port individually and all four simultaneously on a real Wii Mini; confirm the console detects every controller independently.
- [ ] Expand Joybus command/report coverage required by the console and games; the firmware currently implements probe, origin, and standard mode-3 poll.
- [ ] Build and test `wii_hstx_colorbar` for stable 480p output across multiple monitors and validate HDMI/HSTX signal integrity.
- [ ] Implement AVE YCbCr/I2S capture and sync/genlock; measure sync stability, audio, latency, and display compatibility.

## Stage 5 — Integration and controls

- [ ] Implement the hardware adapter for power-sense, mux, and storage signals while keeping `storage_policy.py` fail-closed decisions intact.
- [ ] Add remote power/reset GPIO hardware adapter only after confirming pins, polarity, pulse durations, and isolation on the real board (host-tested policy/controller is in `board_control.py`).
- [ ] Add TMP102 I2C and PWM/tachometer hardware adapters and verify on hardware (host-tested bounded fan curve and fail-safe fallback are in `thermal_policy.py`).
- [ ] Test repeated USB mode switches, Wii power on/off, failed unmounts, stale signals, physical button presses, and power loss without data loss or storage corruption.
- [ ] Add SWD/OpenOCD and hub reset support only after validating wiring and electrical behavior.

## Documentation and release readiness

- [x] Align root `README.md` and `software/pi-zero/design.md` with the four-port Bluetooth plan and WIP status.
- [ ] Synchronize the specification, BOM, and pin maps with measured schematics; clearly distinguish verified items from proposed ones.
- [ ] Publish assembly instructions, revision-specific pinouts, acceptance tests, fabrication outputs, and safety warnings once ERC, DRC, and bench tests are complete.

## Out of scope for the current Bluetooth design

- [ ] Wired GameCube controller sockets and rumble power are not included. If physical wired controllers are desired alongside Bluetooth, design a Joybus host interface and selection/muxing as a separate feature; do not wire sockets directly to the GPIOs currently emulating controllers.
