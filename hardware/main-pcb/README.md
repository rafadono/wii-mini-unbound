# Main PCB

Hierarchical KiCad project for the 4-layer AIO main board (USB-C PD, RP2350B, USB hub, and Pi Zero 2 W carrier). Open `main-pcb.kicad_pro` in KiCad 8/9; the root schematic is `main-pcb.kicad_sch`.

The root schematic separates the design into four functional sheets:

| Sheet | Scope |
| --- | --- |
| `01_Power.kicad_sch` | USB-C PD and power tree |
| `02_USB_Storage.kicad_sch` | USB hub, Pi Zero 2 W, and internal storage |
| `03_RP2350_Video_GC.kicad_sch` | RP2350B video pipeline, HDMI, and GameCube ports |
| `04_Control_Thermal.kicad_sch` | microSD, remote controls, telemetry, and fan |

These are structural placeholders, not captured circuits. Component selection, wiring, footprints, and ERC validation remain to be completed against the [hardware specification](../../docs/wii_mini_aio_spec.md) and verified board interfaces.

The software target now supports four emulated Joybus ports. The hardware design is being revised to route RP2350B GPIO28–31 through a 24-circuit FFC-2 to Wii Mini ports 1–4. Ports 2 and 3 are expected to require GPU-adjacent motherboard taps; their exact pads are not identified or verified. See the [QSB four-port map](../qsb/joybus-four-port-map.csv). Do not treat the current placeholder schematic as a four-port implementation or connect it to a console before continuity and logic-level checks.

The [preliminary BOM](bom.csv) is extracted from the specification and is not order-ready. See the [interface risk register](../../docs/hardware_interface_risks.md) for the open power-margin, USB-gadget, and verification gates.
