# Wii Mini Unbound

> **Work in Progress (WIP) — Design & Prototyping Stage.**
> This repository is **not** ready to fabricate, solder, or install on a Wii Mini. The KiCad files are structural placeholders, no QSB artwork or PCB layout exists yet, and no design in this repo has been electrically verified on real console hardware.

Open-source All-in-One hardware mod concept for the Nintendo Wii Mini (`RVO-CPU-01`): a planned 4-layer KiCad PCB featuring USB-C PD, RP2350B HSTX HDMI, 4-port emulated GameCube Joybus (Bluetooth controllers), Pi Zero 2 W Wi-Fi/SFTP, internal USB storage, and native microSD passthrough.

## Motivation

The Wii Mini is Nintendo's most stripped-down Wii revision—shipped without Wi-Fi, SD slot, GameCube ports, or component video—yet its core silicon still supports almost all of those capabilities. **Wii Mini Unbound** exists to:

- **Modernize and improve the hardware:** Replace the bulky power brick, composite-only output, and missing I/O with USB-C PD, digital Mini-HDMI, wireless 4-player GameCube controller support, Wi-Fi/SFTP storage access, and quiet active cooling in a clean, open-source package.
- **Build in stages of increasing complexity:** Rather than requiring an all-or-nothing jump into micro-soldering and 4-layer PCB design, the project is intentionally broken into independent stages—from Pi Zero software and benchtop RP2350 prototyping up to QSB reverse-engineering and full AIO board integration—so anyone can learn, test, or contribute at their own level.
- **Have fun building open hardware:** Above all, this is a passion project for retro-gaming and embedded engineering—exploring what can be done when a community documents, experiments, and pushes neglected console hardware further just because it is fun to build.

## Current status

| Area | Status | Notes |
| --- | --- | --- |
| Architecture & spec | WIP (draft) | Documented in [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md); open risks tracked in [docs/hardware_interface_risks.md](docs/hardware_interface_risks.md) |
| KiCad schematics (`main-pcb`) | Placeholder only | Hierarchical sheet stubs exist; no symbols, wiring, footprints, or PCB layout |
| QSB (`hardware/qsb/`) | Docs / map only | Split `QSB-Video` + `QSB-IO` plan (`RVO-CPU-01` first); no schematic or PCB; P2/P3 motherboard pads unverified |
| Mechanical (`hardware/mechanical/`) | Concept only | 3D-printed bracket reusing DVD drive standoffs; no CAD model yet (community CAD help wanted) |
| Preliminary BOM | Specification only | Major ICs/connectors listed in [hardware/main-pcb/bom.csv](hardware/main-pcb/bom.csv); passives and final MPNs missing |
| Pi Zero 2 W software | Host-tested core | Fail-closed storage policy, thermal fan-curve policy, guarded power/reset policy, startup config validator, NAT helper, SDL 4-port controller bridge; no AX88772 proof, GPIO/I2C adapters, or SFTP service yet |
| RP2350B firmware | Host-tested core | Protocol/report/wire C core tested on host; Pico SDK targets (`controller_link_probe`, `joybus_emulator`, `hstx_colorbar`) not yet built/measured on hardware; no AVE capture/genlock |

## Planned architecture (Rev A baseline)

```mermaid
flowchart LR
  USBC["USB-C PD (100W target)"] --> PWR["STUSB4500 + 12V / 5.1V Bucks + 3.3V LDO"]
  PWR --> WII["Wii Mini (RVO-CPU-01)"]
  PWR --> SYS["Main PCB + Peripherals"]

  WII -->|"FFC-1: AVE 1.8V YCbCr/I2S"| RP["RP2350B (HSTX HDMI + 4x Joybus PIO)"]
  RP -->|"Mini-HDMI 480p"| TV["Display"]

  PI["Raspberry Pi Zero 2 W"] -->|"SPI (4 controller slots)"| RP
  RP -->|"FFC-2: Joybus P1-P4 (open-drain)"| WII

  PI <-->|"USB mux (hardware interlock)"| HUB["USB2514B Hub"]
  WII <-->|"USB mux (hardware interlock)"| HUB
  HUB --> USB["Internal USB-A Storage"]
  WII -->|"FFC-2: passive passthrough"| SD["microSD Slot"]
```

## Planned features (Rev A baseline)

| Subsystem | Implementation | Status |
| --- | --- | --- |
| Power | USB-C PD 100 W target (20 V / 5 A, `STUSB4500`), 12 V / 5.1 V bucks (`TPS54560B`), 3.3 V LDO (`LDL1117S33R`) | Spec only; load budget unverified |
| Video / Audio | Mini-HDMI 480p via `RP2350B` HSTX, digital YCbCr + I2S tap from `AVE-RVL` | Color-bar prototype code; AVE capture unimplemented |
| Controllers | 4x emulated GameCube controller ports (Joybus) driven by Bluetooth pads via Pi Zero 2 W + SPI | Software/host-tested; P2/P3 motherboard pads unverified |
| Networking | Pi Zero 2 W USB-Ethernet gadget with routed/NAT Wi-Fi forwarding | NAT helper exists; AX88772 compatibility unverified |
| Storage | Internal USB-A (`USB2514B` hub), SFTP/Samba access when Wii is off | Safety policy host-tested; no GPIO/mux/SFTP service yet |
| Misc | Native microSD passthrough, remote Power/Reset, SWD, PWM fan (`TMP102`) | Spec only |

## Documentation

- [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md) — Full hardware specification and design guide (WIP)
- [docs/hardware_interface_risks.md](docs/hardware_interface_risks.md) — Interface map, risk register, and validation gates
- [TODO.md](TODO.md) — Tracked remaining work across hardware, firmware, software, and docs
- [hardware/main-pcb/README.md](hardware/main-pcb/README.md) — Main PCB placeholder project and [bom.csv](hardware/main-pcb/bom.csv)
- [hardware/qsb/README.md](hardware/qsb/README.md) — Split 4-port QSB plan and [joybus-four-port-map.csv](hardware/qsb/joybus-four-port-map.csv)
- [hardware/mechanical/README.md](hardware/mechanical/README.md) — Internal 3D-printed mounting bracket concept (reuses DVD drive standoffs)
- [firmware/rp2350/README.md](firmware/rp2350/README.md) — RP2350B firmware and host tests
- [software/pi-zero/README.md](software/pi-zero/README.md) and [software/pi-zero/design.md](software/pi-zero/design.md) — Pi Zero 2 W software architecture and tests

## Repository layout

```
docs/                Specifications, risk register, design notes
hardware/main-pcb/   KiCad project placeholder for the AIO main board
hardware/qsb/        Split QSB documentation and proposed 4-port pin map
hardware/mechanical/ 3D-printed mounting bracket concept (DVD standoffs)
firmware/rp2350/     RP2350B firmware (HSTX test, Joybus PIO, SPI protocol)
software/pi-zero/    Pi Zero 2 W Python services, tools, and tests
```

## Tooling

- KiCad 8 / 9
- Pico SDK 2.x (RP2350)
- Python 3.11+ / `uv` (Pi Zero 2 W software & tests)
- Raspberry Pi OS Lite (Pi Zero 2 W)

## Running host tests

```sh
python -m unittest discover -s software/pi-zero/tests -v

cc -std=c11 -Wall -Wextra -Werror -pedantic \
  -Ifirmware/rp2350/include \
  firmware/rp2350/src/controller_protocol.c \
  firmware/rp2350/src/joybus_report.c \
  firmware/rp2350/src/joybus_wire.c \
  firmware/rp2350/tests/test_controller_protocol.c \
  -o /tmp/wii-controller-protocol-test
/tmp/wii-controller-protocol-test
```

## Contributing and community help wanted

Community contributions are strongly encouraged. This is an open-source hardware and software effort, and help from hardware engineers, console modders, firmware developers, and testers is welcome to improve and complete the project.

Because official Nintendo schematics for the Wii Mini are not publicly available, community-sourced reference material is especially valuable:

- **High-resolution motherboard photos:** Top and bottom photos of different Wii Mini revisions (`RVO-CPU-01`, `RVO-CPU-10`, or any other revision) taken flat/orthogonally with a ruler or caliper in frame for 1:1 scale calibration.
- **Continuity and pad measurements:** Verified trace continuity maps, especially for GameCube Joybus Ports 2 and 3 next to the GPU, plus `AVE-RVL` and connector pin-1 orientations.
- **KiCad design and review:** Schematic capture, footprint verification, 4-layer PCB layout, ERC/DRC checks, and power/thermal budget review.
- **3D CAD / mechanical design:** Designing a PETG/ASA internal mounting bracket in [`hardware/mechanical/`](hardware/mechanical/README.md) that reuses the removed DVD drive screw bosses for PCB support, rear I/O strain relief, flex routing, and Noctua fan mounting.
- **Bench testing:** Empirical validation of USB-Ethernet `AX88772` gadget compatibility on a real Wii Mini, RP2350B Pico SDK builds, logic-analyzer Joybus captures, and AVE video/audio capture.

Open an issue or pull request with measurements, photos, or improvements. Clearly label what was measured on real hardware versus proposed from documentation.

## Support

If you would like to support hardware prototyping, test boards, and development time, you can leave a tip on [Ko-fi](https://ko-fi.com/rafadono).

## Licensing

Hardware designs are licensed under CERN-OHL-S-2.0, software and firmware under MIT, and documentation under CC-BY-4.0. See [LICENSE](LICENSE) for scope and [LICENSES/](LICENSES/) for full texts.

## Disclaimer

This project involves soldering to the Wii Mini motherboard and handling USB-C PD voltages up to 20 V. Proceed at your own risk. Not affiliated with Nintendo.
