# Project TODO

> **Status: Work in Progress (WIP).**
> The project runs in three phases: **Phase 1** builds a better Wii Mini with existing mods ([plan](docs/phase1_existing_mods.md)), **Phase 2** designs an open HDMI mod for the Wii Mini ([plan](hardware/hdmi-mod/README.md)), and **Phase 3** is an optional all-in-one board ([spec](docs/wii_mini_aio_spec.md), revision 4.0). Decisions and prior art: [docs/architecture.md](docs/architecture.md). Nothing has been verified on a real Wii Mini yet. Do not fabricate or solder based solely on assignments in this repository.
>
> **Community contributions welcome:** Because official Nintendo schematics are not publicly available, high-resolution scale-referenced photos of different Wii Mini motherboard revisions (`RVO-CPU-01`, `RVO-CPU-10`, etc.), continuity measurements, KiCad help, and bench test reports are especially appreciated via issues or pull requests.

## Next steps (in order)

1. Phase 1 recon: open the console, confirm the revision, take scaled photos, find a supply that is off in standby, and locate the port 1/4 test pads.
2. Phase 1 network test: softmod + NAND backup, then AX88772 + Ethernet Enabler + **Mario Kart Wii on Wiimmfi**. Choose network path E or W.
3. Phase 2 H0: Pico 2 HSTX colour bars (`wii_hstx_colorbar`).
4. Phase 2 H1 (go/no-go): the real Wii Mini's `AVE-RVL` digital bus to HDMI through a Pico 2.
5. Phase 1: remaining mods (SDRST, miniRGBii, BlueRetro on ports 1/4, USB-C, fan), documenting what is new for the Mini.

## Phase 1 — Existing mods ([plan](docs/phase1_existing_mods.md))

- [ ] Inspect a real Wii Mini, record the motherboard revision (`RVO-CPU-01` or other), take dimensioned photos of both sides, and confirm connector orientations.
- [ ] Identify a supply that is off in standby and can power an ESP32 (~0.5 A peaks at 3.3 V, or 5 V into the dev board's regulator); measure it in standby and with the Wii on. Phase 2 and Phase 3 reuse this measurement (`WII_3V3_SENSE`).
- [ ] Softmod with BlueBomb Micro (from a Linux PC or any Raspberry Pi), install Priiloader, and dump a full NAND backup. Follow the `nowifi` IOS80 procedure before any System Menu change.
- [ ] **Network test (decision D4):** AX88772-family USB-Ethernet adapter through a powered hub, Ethernet Enabler, Wiimmfi patch (Priiloader automatic disc patching or USB Loader GX); play Mario Kart Wii online and try WiiLink. Record which adapters work and the result in `docs/architecture.md` §5.
- [ ] If online play over Ethernet fails, or fully internal Wi-Fi is preferred: restore the native Wi-Fi following the community Wii Mini Wi-Fi guide (Wii Wi-Fi card, 20-pin Molex `0529910208`, passives, two U.FL antennas, Wiini SD patcher, original System Menu 4.3 with IOS 36/58/80). Installing Wii IOS without the card or patch bricks the console.
- [ ] Install the original Wii System Menu once, after the hardware that needs it (miniRGBii, Wi-Fi), following the Wii Mini hacking guides.
- [ ] Install SDRST (microSD + Reset) and miniRGBii (480p component).
- [ ] **BlueRetro on ports 1 and 4:** flash the GameCube build to an `ESP32-WROOM-32`/`-32UE` dev board; wire data to the port 1/4 test pads through 100 Ω each (no pull-up), power from the standby-off supply, ground near the pads. Confirm from the BlueRetro documentation which GPIOs drive GameCube ports and record the release used.
- [ ] Verify each port in Wii and GameCube (Nintendont) software; pairing and reconnection; range with the case closed; no current into the data lines with the Wii off. Capture probe/origin/poll traces from BlueRetro and from a real GameCube controller as reference vectors.
- [ ] (Optional) Enable ports 2 and 3: build abzman's 4-port GameCube ESD board (Unlicense, `abzman/wii-mini-boards`), locate the port 2/3 lines beside the GPU, and route all four data lines through it before connecting BlueRetro.
- [ ] Install the USB-C PD kit and the Noctua fan.
- [ ] Test a homebrew FTP server (e.g., ftpii) with a USB drive on the hub; confirm USB Loader GX / Nintendont load from the drive.
- [ ] Write up the Phase 1 build in `docs/phase1_existing_mods.md`: what worked, photos, and the measurements later phases need.

## Phase 2 — Open HDMI mod ([plan](hardware/hdmi-mod/README.md))

- [ ] **H0:** build `wii_hstx_colorbar` with Pico SDK 2.x and get stable 480p colour bars on several displays.
- [ ] **H1 (go/no-go):** tap the real Wii Mini's `AVE-RVL` digital bus through a `74AVC16T245` breakout into the Pico 2 and show the console's image over HDMI. Use picoAVE as a reference only (GPL-3.0). If it fails, document why and re-evaluate Phase 3 (fallback: component video).
- [ ] **H2:** full-quality capture with sync/genlock (`CLOCK_GPIN0` or an external clock generator); handle the console's 480i/480p/240p modes.
- [ ] **H3:** HDMI audio (TERC4 data islands) or the I2S DAC fallback.
- [ ] **H4:** schematic and 4-layer layout of the small HDMI board (`RP2350A`, `SN74AVC16T245`, HDMI connector with pin 18 +5 V, HPD, DDC, ESD); connector exit and mounting; ERC/DRC.
- [ ] **H5:** installation guide, test procedure, known-good displays, and release.

## Phase 3 — All-in-one board (optional; [spec](docs/wii_mini_aio_spec.md))

Start only after Phase 2 H1 passes and the Phase 1 measurements are in.

### QSB and interfaces

- [ ] Identify Joybus signals 1–4. Ports 2 and 3 have no protection parts on the motherboard: locate and continuity-test them, and use them only with a series resistor and ESD clamp at the pad.
- [ ] Review the proposed map in [`hardware/qsb/joybus-four-port-map.csv`](hardware/qsb/joybus-four-port-map.csv): ports 1–4 on FFC-2 pins 13, 21, 22, and 14; ESP32 GPIOs from the Phase 1 BlueRetro build.
- [ ] Select a 24-circuit FFC-2 connector, contact orientation, mating flex cable, and KiCad footprint; update `J7` in [`hardware/main-pcb/bom.csv`](hardware/main-pcb/bom.csv).
- [ ] Capture the split QSB (`QSB-Video` from the Phase 2 HDMI tap, `QSB-IO` for `FFC-2`, `RVO-CPU-01` first) with all four Joybus routes (console pull-up only), a 100 Ω series resistor and ESD clamp at each Joybus pad, grounds, and test points.
- [ ] Fabricate test QSBs; measure continuity, shorts, USB 2.0 signal integrity on `FFC-2` (or a short twisted pair), logic levels, and open-drain behaviour with a current-limited supply and logic analyzer before connecting a console.

### Main PCB and power

- [ ] Replace the KiCad placeholder sheets with complete schematics for power, RP2350B/HDMI + ESP32/Joybus, USB/storage, and thermal control.
- [ ] Capture Sheet 1 from the `STUSB4500` and `TPS54560B` vendor reference designs; do not adapt a single-rail Wii USB-C board. Add `U27` (`3V3_BT`) for the ESP32.
- [ ] Place the ESP32 module and its U.FL antenna path following Espressif's module layout guidelines (antenna near a vent, away from the RF shield).
- [ ] Select MPNs, footprints, and values for every component; complete the BOM; run ERC, 4-layer layout, and DRC.
- [ ] Freeze the RP2350B pinout (spec Sheet 3; architecture §6.1) and create a Pico SDK board profile. [`rp2350b-four-port.cmake`](firmware/rp2350/rp2350b-four-port.cmake) belongs to the fallback path only.
- [ ] Write the RP2350B housekeeping firmware: inverted fan PWM + tachometer, `TMP102`, bounded fan curve with fail-safe full speed (port of `thermal_policy.py`), `STUSB4500` status and NVM programming, hub reset; run it alongside HSTX.
- [ ] Bring up the power board alone: current-limited supply and dummy loads, then 60–65 W and 45 W PD sources. Before connecting the console, verify no current flows into the Wii signal pins or 12 V input with the Wii side unpowered.
- [ ] Refine the power budget (≈38 W out / ≈43 W in); measure PD negotiation, ripple (including `3V3_BT`), startup, and inrush under real loads.
- [ ] Verify the hub from the Wii: `VBUS_DET` follows `WII_3V3_SENSE`, all devices enumerate, no 5 V back-feeds the Wii's USB VBUS.
- [ ] Confirm mechanical fit: alignment, connectors, cooling, HDMI clearance, fan, buttons, antennas (ESP32, and Wi-Fi if option W), and whether rear I/O needs a daughterboard.
- [ ] Record the DVD drive screw boss coordinates and clearances; invite a community PETG/ASA bracket in [`hardware/mechanical/`](hardware/mechanical/README.md).

### Stage 6 — Optional Pi Zero 2 W add-on

- [ ] Design an add-on board for `J11` with a Pi Zero 2 W and its own USB mux between `J3` and the drive, with a hardware interlock from `WII_3V3_SENSE`, clean unmount before any role change, and protection against the physical power button while the Pi owns the drive.
- [ ] Prototype Pi Zero 2 W host/device role switching (dwc2 unbind/rebind) before committing to the mux topology.
- [ ] Authenticated SFTP on the user volume; read-only root with a volatile overlay; mount/unmount gated on real mux, Wii power, and disk state, failing closed.
- [ ] Remote power/reset and telemetry adapters only after confirming pins, polarity, pulse durations, and isolation (`board_control.py`, `thermal_policy.py`).
- [ ] (Research) Pi USB gadget emulating an AX88772; CDC-ECM/RNDIS enumeration does not prove compatibility.

### Fallback controller path (only if BlueRetro fails)

- [ ] Build `controller_link_probe` and `joybus_emulator` with Pico SDK 2.x; verify SPI framing/resync and Joybus timing against the Phase 1 reference traces.
- [ ] Test four simultaneous Bluetooth controllers, SDL mappings, reconnects, stale state, and SPI latency on a real Pi.
- [ ] Expand Joybus command/report coverage; the firmware implements probe, origin, and standard mode-3 poll.

## Documentation and release readiness

- [x] Align root `README.md` and `software/pi-zero/design.md` with the four-port Bluetooth plan and WIP status.
- [x] Update all documentation to spec revision 3.0 (Rev A without the Pi).
- [x] Spec revision 3.1: online-play network gate, HDMI feasibility first, ports 1/4 baseline; living reference consolidated in `docs/architecture.md`.
- [x] Reorganize the project into Phase 1 (existing mods), Phase 2 (open HDMI mod), Phase 3 (optional all-in-one).
- [ ] Synchronize the specification, BOM, and pin maps with measured schematics; clearly distinguish verified items from proposed ones.
- [ ] Publish assembly instructions, revision-specific pinouts, acceptance tests, fabrication outputs, and safety warnings once tests are complete. Include BlueRetro attribution and the release used.

## Out of scope for the current Bluetooth design

- [ ] Wired GameCube controller sockets and rumble power are not included. If physical wired controllers are desired alongside Bluetooth, design a Joybus host interface and selection/muxing as a separate feature; do not wire sockets directly to the lines driven by the ESP32.
