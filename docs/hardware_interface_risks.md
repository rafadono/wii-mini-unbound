# Hardware Interface Map and Risk Register

Status: planning baseline only. No Wii Mini board, QSB, or assembled AIO board has been measured in this repository. A specification entry is not a verified electrical connection.

## Interface map

| Interface | Specification assignment | Unverified details | Gate before implementation |
| --- | --- | --- | --- |
| Wii Mini revision | `RVO-CPU-01` target; the specification also names `RVO-CPU-10` | Actual console revision and revision-specific pad geometry | Read the motherboard silkscreen and record dimensioned photos before routing the QSB |
| QSB FFC-1 | 26-pin, 0.5 mm; AVE video/audio bus at 1.8 V | Physical pin-1 orientation, exact AVE pad mapping, and continuity | Verify against the actual motherboard and reference material; continuity-test every pin |
| QSB FFC-2 | 20-pin, 0.5 mm; USB, microSD, Joybus, buttons, and power sense | Pin-1 orientation, exact pads, and signal behavior during power transitions | Verify with a board-specific pin map and continuity tests before connecting the AIO |
| USB-C PD and power rails | STUSB4500; 100 W / 20 V / 5 A source target; 12 V Wii rail and 5.1 V peripheral rail | Contract behavior, cable rating, simultaneous loads, inrush, thermal limits, and protection margins | Use a 5 A e-marked cable; produce a measured load budget and validate PD negotiation and each rail with isolation links open |
| Pi USB Ethernet gadget | Pi Zero 2 W gadget is intended to appear as an AX88772 to the Wii | Wii driver acceptance of gadget descriptors and control requests; Linux gadget function and kernel support | Enumerate on the target Wii and confirm the exact driver binds and transfers data; generic ECM/RNDIS enumeration is insufficient |
| Pi-to-Wi-Fi network | Specification says bridge to onboard Wi-Fi | A Wi-Fi station interface may not support transparent layer-2 bridging without 4-address/WDS support; DHCP, addressing, and Wii routing are unspecified | Prefer a routed/NAT design for the first proof unless the access point and Pi demonstrably support the required bridge mode |
| USB hub and storage mux | USB2514B upstream selects Wii or Pi; downstream port 1 is switched to the Pi; hardware interlock gates mux request | Complete topology, USB role sequence, Pi OTG ID access, power sourcing, and hub reset polarity | Draw and review the complete host/device state table; verify one host per bus and no back-power in both modes |
| Pi-to-RP2350B SPI | RP2350 GPIO32–35 are assigned to SPI0 | Pi header pin numbers, voltage levels, SPI mode/clock, chip-select, framing, reset, and recovery | Agree on a pin-level contract and bench-test with current-limited supplies before enabling controller traffic |
| HDMI/HSTX and AVE capture | RP2350B HSTX to Mini-HDMI; AVE YCbCr/I2S captured from FFC-1 | Signal timing, pin assignment, TMDS electrical implementation, sync/genlock stability, and HDMI monitor compatibility | Complete Stage 2 bench proof-of-concept and validate the HSTX/output and capture path independently |
| Power/reset and fan controls | Pi GPIOs are assigned for optocouplers, TMP102, tachometer, PWM, and hub reset | Pi header pin mapping, polarity, safe pulse widths, pull-ups, PWM electrical interface, and sensor/fan fault thresholds | Confirm against the carrier wiring and component data sheets; test with loads disconnected before console connection |
| 3.3 V logic rail | LDL1117S33R is specified as a 1.2 A rail for logic | Worst-case combined load, regulator dissipation, startup, and transient margin | Calculate load from selected parts and measure thermal/ripple performance before populating the rail |

## Blocking specification inconsistencies and risks

1. **Power budget:** the stated maximum outputs are 12 V × 5 A = 60 W and 5.1 V × 5 A = 25.5 W, or 85.5 W combined before conversion losses. Following the user's selection, the input target is now 100 W at 20 V / 5 A, requiring a 5 A e-marked cable. This provides a nominal 14.5 W input-to-output difference at the rails' combined nameplate maxima; conversion losses, other loads, transients, and thermal margins still need calculation and measurement. Do not treat 100 W input as proof that both rails can deliver their maxima simultaneously.
2. **AX88772 compatibility:** a generic Linux Ethernet gadget is not automatically an AX88772 emulation. The target Wii driver must recognize the device and its protocol; this remains an empirical Stage 1 gate.
3. **Network topology:** “bridge to Wi-Fi” needs qualification. Keep layer-2 bridging unclaimed until the Pi Wi-Fi client and access point support it; routed/NAT is the safer initial architecture to test.
4. **Incomplete manufacturing BOM:** the specification BOM lists major parts but does not capture all parts described in the schematics, including many passives, inductors, catch diodes, crystals, ESD parts, and some switches/protection components. `hardware/main-pcb/bom.csv` is therefore a preliminary extraction, not an order-ready BOM.
5. **Converter topology:** the overview wording has been corrected to call the TPS54560 stages buck converters. The detailed design specifies external catch diodes; verify the exact part, rectifier topology, and calculations against its data sheet before capture.
6. **No EDA sign-off:** the KiCad files are structural placeholders. No symbol/footprint assignments, net connectivity, ERC, PCB layout, or DRC have been completed.
7. **Power-on during Pi storage access:** if Wii power sense directly forces the USB mux toward the console, powering on while the Pi has the drive mounted may disconnect it without a clean unmount. Confirm the hardware blocks or safely sequences this transition, including the physical power button; a software-only guard cannot control a manual button press.

## Evidence and change control

The assignments above are transcribed from [the project specification](wii_mini_aio_spec.md). Mark an item verified only after recording the measurement, schematic source, data-sheet reference, or bench result that closes its gate. Update this register when the design changes; do not silently promote assumptions to verified facts.
