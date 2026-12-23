# Quick Solder Board (QSB)

The QSB connects the Wii Mini motherboard to the AIO main PCB. The four-port
Bluetooth design uses the RP2350B as four independent Joybus controller
targets; it does not add GameCube sockets or connect wired controllers to the
RP2350 GPIOs.

## Split QSB and prototyping strategy

Motherboard tap zones on the Wii Mini (`AVE-RVL`, microSD test points, rear USB pads, Joybus P1/P4 pads, GPU-adjacent P2/P3 lines, and Power/Reset) are physically separated by tall components and heatsinks. A single monolithic rigid QSB is mechanically fragile and hard to align.

- **Prototyping (Stages 1–2):** Use short discrete wires (30 AWG / magnet wire, short twisted pair for USB, tight ground returns for video) with off-the-shelf breakouts (Pico 2, `74AVC16T245`, Mini-HDMI) to validate firmware and signals before fabricating QSBs.
- **Production (Stages 3–4):** Split the tap interface into two local boards (rigid 0.8 mm or FPC flex) connected via short FFCs:
  - **`QSB-Video` (`FFC-1`, 26-pin):** Local to `AVE-RVL` for 1.8 V YCbCr + I2S.
  - **`QSB-IO` (`FFC-2`, 24-pin):** Local to microSD, USB, Joybus, and Power/Reset (with short local leads or a sub-flex to GPU-adjacent P2/P3 pads once verified). Keep `FFC-2` as short as possible for USB 2.0 High-Speed (90 ohm differential); fall back to a dedicated short twisted pair for USB if signal integrity requires it.

## Board revision strategy

The AIO main PCB (`hardware/main-pcb/`) is revision-agnostic because it connects strictly through `FFC-1` (26-pin) and `FFC-2` (24-pin). Only the QSBs depend on Wii Mini motherboard pad geometry.

- **Primary target (`RVO-CPU-01`):** Most common and best-documented revision; the first `QSB-Video` and `QSB-IO` schematics and layouts will target `RVO-CPU-01`.
- **Deferred variant (`RVO-CPU-10`):** Not yet supported. Supporting `RVO-CPU-10` only requires revision-specific QSB variants once a real `RVO-CPU-10` motherboard is inspected, photographed at 1:1 scale, and continuity-mapped.

Because official Nintendo schematics are not publicly available, community-contributed high-resolution top/bottom photos (with a ruler for scale) and continuity measurements for both `RVO-CPU-01` and `RVO-CPU-10` are strongly welcomed.

## Four-port revision

The planned FFC-2 interface changes from 20 to 24 circuits at 0.5 mm pitch.
Pins 21 and 22 carry Joybus ports 2 and 3, while pins 13 and 14 retain ports 1
and 4. Pins 23 and 24 are ground. Both mating connectors and the flex cable
must use the same 24-circuit pin order and verified contact orientation.

| Wii Mini port | RP2350B GPIO | RP2350 slot | FFC-2 pin | Motherboard endpoint |
| --- | ---: | ---: | ---: | --- |
| 1 | 28 | 0 | 13 | Factory test pad; verify continuity on the target board |
| 2 | 29 | 1 | 21 | GPU-adjacent line; exact pad not identified |
| 3 | 30 | 2 | 22 | GPU-adjacent line; exact pad not identified |
| 4 | 31 | 3 | 14 | Factory test pad; verify continuity on the target board |

The RP2350 PIO implementation uses open-drain-style signaling. Preserve one
verified pull-up and series-protection path per Joybus line; do not connect a
second active driver to the same line. Retain the existing FFC-2 ground pins
and add grounds on pins 23 and 24 rather than repurposing existing grounds.

The `miniGCii` reference documents the accessible Port 1/4 test pads and says
all four controller GPIO lines are present beside the GPU, but it does not
give verified Port 2/3 pad coordinates. Those two endpoints must be identified
by board-specific inspection and continuity testing before the QSB artwork or
assembly is released. The present repository contains no captured QSB
schematic or PCB layout, so this pin map is a design change, not a
manufacturing-ready board.

See [the four-port net map](joybus-four-port-map.csv),
[the hardware interface risk register](../../docs/hardware_interface_risks.md),
and [the full hardware specification](../../docs/wii_mini_aio_spec.md).
