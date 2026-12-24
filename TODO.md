# Project TODO

> **Status: Work in Progress (WIP).**
> Architecture: spec revision 3.1 (Rev A without the Pi). BlueRetro on an ESP32 drives the GameCube ports (1 and 4 baseline, 2 and 3 optional), the RP2350B handles video and housekeeping, the network path for online play is chosen at the Stage 1 gate, and the Pi Zero 2 W is an optional Stage 6 add-on. HDMI feasibility on a real Wii Mini (Stage 2.0a) and the BlueRetro gate (Stage 2.0b) come before any PCB work. Decisions: [docs/architecture.md](docs/architecture.md). Hardware remains in the design phase: there are no captured schematics, no PCB layout, and no verification on a real Wii Mini console. Do not fabricate or solder based solely on assignments in this repository.
>
> **Community contributions welcome:** Because official Nintendo schematics are not publicly available, high-resolution scale-referenced photos of different Wii Mini motherboard revisions (`RVO-CPU-01`, `RVO-CPU-10`, etc.), continuity measurements, KiCad help, and bench test reports are especially appreciated via issues or pull requests.

## Next steps (in order)

1. Stage 0: open the console, confirm the revision, take scaled photos, and find a Wii rail that is off in standby.
2. Stage 1: softmod + NAND backup; AX88772 + Ethernet Enabler + **Mario Kart Wii on Wiimmfi**; homebrew FTP to a USB drive. Choose network path E or W.
3. Stage 2.0a (HDMI feasibility): Pico 2 colour bars, then the real Wii Mini's `AVE-RVL` digital bus to HDMI.
4. Stage 2.0b (BlueRetro gate): ESP32 dev board with BlueRetro on ports 1 and 4; decide BlueRetro or fallback.
5. Stage 2: fan/PD housekeeping firmware, then full capture with audio.

Rationale, decisions, and prior art: [docs/architecture.md](docs/architecture.md) (order of work in Section 9) and [spec Section 1](docs/wii_mini_aio_spec.md#design-principles-build-vs-reuse).

## Hardware blockers

- [ ] Inspect a real Wii Mini, record the motherboard revision (`RVO-CPU-01` or other), take dimensioned photos, and confirm connector orientations.
- [ ] Identify a Wii rail that is off in standby for `WII_3V3_SENSE`. It enables the ESP32 rail and the hub, so a rail that stays up in standby would leave the ESP32 powered.
- [ ] Identify Joybus signals 1–4 on that revision. Ports 1 and 4 have documented pads; locate Ports 2 and 3 next to the GPU and verify every point with continuity testing. Do not assume coordinates from another revision are equivalent. Ports 2 and 3 have no protection parts on the motherboard: measure them, and only use them with a series resistor and ESD clamp at the pad.
- [ ] Review the proposed map in [`hardware/qsb/joybus-four-port-map.csv`](hardware/qsb/joybus-four-port-map.csv): ports 1–4 on FFC-2 pins 13, 21, 22, and 14; ESP32 GPIOs set at the Stage 2.0b gate.
- [ ] Select a 24-circuit FFC-2 connector, contact orientation, mating flex cable, and matching KiCad footprint; verify the updated `J7` placeholder in [`hardware/main-pcb/bom.csv`](hardware/main-pcb/bom.csv) once the MPN is chosen.
- [ ] Capture the actual split QSB schematics and layouts (`QSB-Video` for `FFC-1` and `QSB-IO` for `FFC-2`, targeting `RVO-CPU-01` first) including all four Joybus routes (no AIO-side pull-ups; console pull-up only), a 100 Ω series resistor and ESD clamp at each Joybus pad (required for ports 2 and 3), grounds, and test points. `hardware/qsb/` currently contains documentation only.
- [ ] Fabricate test `QSB-Video` / `QSB-IO` boards first (after Stage 1–2 discrete-wire bench validation); measure continuity, shorts, USB 2.0 signal integrity on `FFC-2` (or evaluate a dedicated short twisted pair), logic levels, and open-drain behavior with a current-limited supply and logic analyzer before connecting them to a console.

## Stage 1 — Console, network, and file transfer (off-the-shelf parts)

- [ ] Softmod with BlueBomb Micro (from a Linux PC or any Raspberry Pi), install Priiloader, and dump a full NAND backup. Follow the `nowifi` IOS80 procedure in the spec before any System Menu change.
- [ ] Connect an off-the-shelf AX88772-family USB-Ethernet adapter to the Wii Mini through a USB hub and run Ethernet Enabler; record which silicon revisions work. Then add an Ethernet-side Wi-Fi client bridge (travel router in client/WISP mode).
- [ ] **Network gate (D4):** enable the Wiimmfi patch (Priiloader automatic disc patching or USB Loader GX) and play Mario Kart Wii online over Ethernet; also try WiiLink. Record the result in `docs/architecture.md` §5.
- [ ] If online play over Ethernet fails, or fully internal Wi-Fi is preferred: restore the native Wi-Fi following the community Wii Mini Wi-Fi guide (Wii Wi-Fi card, 20-pin Molex `0529910208`, passives, two U.FL antennas, Wiini SD patcher, original System Menu 4.3 with IOS 36/58/80). Keep a NAND backup and BootMii/Priiloader recovery: installing Wii IOS without the card or patch bricks the console.
- [ ] Test a homebrew FTP server on the Wii (e.g., ftpii) with a USB drive on the same hub: confirm it reaches USB storage on the Wii Mini, measure transfer speed, and check that USB Loader GX / Nintendont load from the drive. Record the result in the spec; if it fails, file access means removing the drive or building Stage 6.

## Stage 2 — Controllers, video, and housekeeping

- [ ] **Stage 2.0a HDMI feasibility (first):** build `wii_hstx_colorbar` with Pico SDK 2.x and get stable 480p colour bars; then tap the real Wii Mini's `AVE-RVL` digital bus through a `74AVC16T245` breakout and show the console's image over HDMI. Use picoAVE as a reference only (GPL-3.0). If it fails, document why and re-evaluate the project before PCB spend (fallback: component video).
- [ ] **Stage 2.0b BlueRetro gate:** flash BlueRetro (GameCube build) to an `ESP32-WROOM-32`/`-32UE` dev board; power it from a bench 3.3 V supply switched by the Wii's standby-off rail; wire it to the Port 1 and Port 4 test pads. Add Ports 2 and 3 only after identifying them and fitting a series resistor and ESD clamp at each pad.
- [ ] Confirm from the BlueRetro documentation which ESP32 GPIOs and firmware build drive four GameCube ports, and record the release used.
- [ ] Verify each port is detected independently in Wii and GameCube (Nintendont) software; pairing and reconnection of your controllers; BlueRetro web configuration.
- [ ] Measure button-to-Joybus latency on a logic analyzer, and range/dropouts with the antenna inside the closed case next to the Wii's own Bluetooth module.
- [ ] Verify no current flows into the Joybus lines with the Wii off, in both power-up orders, and that BlueRetro leaves the lines without internal pull-ups.
- [ ] Capture probe (`0x00`), origin (`0x41`), and poll (`0x40 03 00`) from BlueRetro and from a real GameCube controller; store the traces as reference vectors.
- [ ] Record the gate decision in the spec. If BlueRetro fails: revive the fallback (RP2350B Joybus firmware + a controller source) and restore the Rev 2.3 SPI routing.
- [ ] Test the HSTX output across multiple monitors; validate HDMI/HSTX signal integrity.
- [ ] Write the RP2350B housekeeping firmware: fan PWM (inverted by the open-drain stage) + tachometer, `TMP102` reads, bounded fan curve with fail-safe full speed (port of `software/pi-zero/src/wii_mini_unbound/thermal_policy.py`), `STUSB4500` status and NVM programming, hub reset. Run it alongside HSTX on a Pico 2.
- [ ] Implement HDMI audio (TERC4 data islands) on HSTX, or populate the `PCM5102A` + 3.5 mm audio fallback. The current HSTX target is DVI (video only).
- [ ] Implement AVE YCbCr/I2S capture and sync/genlock; measure sync stability, audio, latency, and display compatibility.

## Main PCB and power (Stages 3–5)

- [ ] Start schematic capture only after the Stage 2 exit gate, so the board carries only the chosen controller path.
- [ ] Replace the KiCad placeholder sheets with complete schematics for power, RP2350B/HDMI + ESP32/Joybus, USB/storage, and thermal control.
- [ ] Capture Sheet 1 from the `STUSB4500` and `TPS54560B` vendor reference designs (layout and values); do not adapt a single-rail Wii USB-C power board, which lacks the 5.1 V / 3.3 V rails and power sense. Add `U27` (`3V3_BT`) for the ESP32.
- [ ] Place the ESP32 module and its U.FL antenna path following Espressif's module layout guidelines (keep-out under the module edge, antenna near a vent, away from the RF shield).
- [ ] Select MPNs, footprints, and values for every component; complete the BOM with passives, magnetics, and protection parts. Run ERC, 4-layer PCB layout, and DRC.
- [ ] Freeze the RP2350B pinout (spec Sheet 3; audit Section 5.1) and create a Pico SDK board profile with flash and reset settings. [`firmware/rp2350/rp2350b-four-port.cmake`](firmware/rp2350/rp2350b-four-port.cmake) belongs to the fallback path and must not be used for the Rev A board.
- [ ] Bring up the power board alone first: current-limited supply and dummy loads on `12V_WII` and `5V1_SYS`, then 60–65 W and 45 W PD sources. Before connecting the console, verify that no current flows into the Wii signal pins or 12 V input while the Wii side is unpowered.
- [ ] Refine the estimated simultaneous power budget (≈38 W out / ≈43 W in), losses, transients, and thermal margin; measure PD negotiation, ripple (including `3V3_BT` during Bluetooth activity), startup, and inrush under real loads.
- [ ] Verify the hub from the Wii: `VBUS_DET` follows `WII_3V3_SENSE`, the drive, AX88772 adapter, and external port enumerate, and no 5 V back-feeds the Wii's USB VBUS.
- [ ] Confirm the supported Wii Mini revision and mechanical dimensions; verify alignment, connectors, cooling, HDMI clearance, fan fit, button access, antenna placement, and whether rear I/O ports fit on the main PCB or require a passive rear I/O daughterboard before ordering production PCBs.
- [ ] Record factory DVD drive screw boss coordinates and vertical clearances, and invite a community-designed PETG/ASA mounting bracket in [`hardware/mechanical/`](hardware/mechanical/README.md) (PCB carrier, rear I/O strain relief, flex guides, Noctua 40 mm fan mount, antenna mount).

## Stage 6 — Optional Pi Zero 2 W add-on

- [ ] Design an add-on board for expansion header `J11` with a Pi Zero 2 W and its own USB mux between `J3` and the internal drive, re-introducing the Rev 2.3 safety logic: hardware interlock from `WII_3V3_SENSE`, clean unmount before any role change, and protection against the physical power button while the Pi owns the drive.
- [ ] Prototype Pi Zero 2 W host/device role switching (dwc2 driver unbind/rebind) before committing to the mux topology.
- [ ] Add authenticated SFTP restricted to the user storage volume; read-only root filesystem with a volatile overlay; implement mount/unmount with real detection of mux state, Wii power state, and disk state, failing closed.
- [ ] Add remote power/reset and telemetry adapters only after confirming pins, polarity, pulse durations, and isolation on the real board (host-tested policies in `board_control.py` and `thermal_policy.py`).
- [ ] (Research) Pi USB gadget emulating an AX88772; enumerating as CDC-ECM/RNDIS does not prove compatibility.

## Fallback controller path (only if BlueRetro fails the Stage 2.0b gate)

- [ ] Build `controller_link_probe` and `joybus_emulator` with Pico SDK 2.x; verify SPI framing/resync and Joybus timing on a logic analyzer against the Stage 2.0 reference traces.
- [ ] Test four simultaneous Bluetooth controllers, SDL mappings, disconnects, reconnects, stale state handling, and SPI latency on a real Pi.
- [ ] Expand Joybus command/report coverage required by the console and games; the firmware currently implements probe, origin, and standard mode-3 poll.

## Documentation and release readiness

- [x] Align root `README.md` and `software/pi-zero/design.md` with the four-port Bluetooth plan and WIP status.
- [x] Update all documentation to spec revision 3.0 (Rev A without the Pi).
- [x] Spec revision 3.1: online-play network gate, HDMI feasibility first, ports 1/4 baseline; living reference consolidated in `docs/architecture.md`.
- [ ] Synchronize the specification, BOM, and pin maps with measured schematics; clearly distinguish verified items from proposed ones.
- [ ] Publish assembly instructions, revision-specific pinouts, acceptance tests, fabrication outputs, and safety warnings once ERC, DRC, and bench tests are complete. Include BlueRetro attribution and the release used.

## Out of scope for the current Bluetooth design

- [ ] Wired GameCube controller sockets and rumble power are not included. If physical wired controllers are desired alongside Bluetooth, design a Joybus host interface and selection/muxing as a separate feature; do not wire sockets directly to the lines driven by the ESP32.
