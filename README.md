# Wii Mini Unbound

> **Work in Progress (WIP) — Design & Prototyping Stage.**
> This repository is **not** ready to fabricate, solder, or install on a Wii Mini. The KiCad files are structural placeholders, no QSB artwork or PCB layout exists yet, and no design in this repo has been electrically verified on real console hardware.

Open-source modernization project for the Nintendo Wii Mini (`RVO-CPU-01`), organized in three phases:

1. **Phase 1 — Existing mods:** a better Wii Mini today with community mods (online play, microSD, 480p, Bluetooth controllers via BlueRetro, USB-C, quiet fan). No custom hardware. [Build plan](docs/phase1_existing_mods.md).
2. **Phase 2 — Open HDMI mod:** a small RP2350 board that taps the Wii Mini's digital video and outputs HDMI. No HDMI mod exists for the Wii Mini yet; this is the project's main contribution. [Plan](hardware/hdmi-mod/README.md).
3. **Phase 3 — All-in-one board (optional):** one integrated board with USB-C PD, HDMI, BlueRetro on four GameCube ports, network, internal storage, and cooling. [Specification](docs/wii_mini_aio_spec.md).

## Motivation

The Wii Mini is Nintendo's most stripped-down Wii revision—shipped without Wi-Fi, SD slot, GameCube ports, or component video—yet its core silicon still supports almost all of those capabilities. Community kits already restore most of them one at a time, so the project starts by using them (Phase 1) and focuses its own design work on what is missing: **digital HDMI for the Wii Mini** (Phase 2). Integrating everything on one board (Phase 3) is optional and mainly adds tidiness ([prior-art survey and decisions](docs/architecture.md)). **Wii Mini Unbound** exists to:

- **Modernize the console with the least new hardware:** reuse proven open mods first, and design only what does not exist.
- **Build in independent stages:** each phase gives a working result on its own, so anyone can learn, test, or contribute at their own level, and a failed experiment never leaves you without a usable console.
- **Share an open HDMI solution for the Wii Mini** that any owner can install, with or without the rest of the project.
- **Have fun building open hardware:** a passion project for retro-gaming and embedded engineering.

## Current status

| Area | Status | Notes |
| --- | --- | --- |
| Phase 1 — existing mods | Planned | [Build plan](docs/phase1_existing_mods.md); network test for online play and BlueRetro on ports 1/4 to be documented on real hardware |
| Phase 2 — HDMI mod | Concept | [Plan](hardware/hdmi-mod/README.md); `hstx_colorbar` HSTX test in `firmware/rp2350`; feasibility on a real Wii Mini (Milestone H1) is the go/no-go |
| Phase 3 — all-in-one | Specification draft | [Spec](docs/wii_mini_aio_spec.md), [risks](docs/hardware_interface_risks.md), placeholder KiCad project, preliminary [BOM](hardware/main-pcb/bom.csv), split QSB plan, bracket concept |
| RP2350 firmware | Host-tested core | HSTX colour-bar test (Phase 2). Fallback Joybus path (C core with host tests, PIO program simulated cycle-by-cycle) kept in case BlueRetro fails. Nothing built with the Pico SDK yet |
| Pi Zero 2 W software | Host-tested core | Only for the optional Phase 3 Stage 6 add-on or the fallback controller path; no hardware adapters |

Decisions, prior-art survey, diagrams, and network options for online play: [docs/architecture.md](docs/architecture.md).

## Phase 3 architecture (optional all-in-one, spec revision 4.0)

```mermaid
flowchart LR
  USBC["USB-C PD (60W, 20V/3A)"] --> PWR["STUSB4500 + 12V / 5.1V Bucks + 3.3V LDOs"]
  PWR --> WII["Wii Mini (RVO-CPU-01)"]
  PWR --> SYS["Main PCB + Peripherals"]

  WII -->|"FFC-1: AVE 1.8V YCbCr/I2S"| RP["RP2350B (Phase 2 HDMI design + fan/PD housekeeping)"]
  RP -->|"Mini-HDMI 480p"| TV["Display"]

  PADS(("Bluetooth controllers")) -.-> ESP["ESP32 + BlueRetro<br/>(on only while the Wii is on)"]
  ESP -->|"FFC-2: Joybus P1-P4 (open-drain)"| WII

  WII -->|"USB (only host)"| HUB["USB2514B Hub"]
  HUB --> USB["Internal USB-A Storage"]
  HUB --> NET["AX88772 adapter (or native Wi-Fi restored on the motherboard)"]
  HUB -.-> EXP["J11: optional Stage 6 Pi add-on"]
  WII -->|"FFC-2: passive passthrough"| SD["microSD Slot"]
```

| Subsystem | Phase 1 (existing mods) | Phase 2 (this project) | Phase 3 (optional all-in-one) |
| --- | --- | --- | --- |
| Power | Wii USB-C PD kit (console only) | — | 60 W PD for console + peripherals (`STUSB4500`, `TPS54560B`) |
| Video / audio | miniRGBii 480p component | **Open HDMI mod (RP2350A + HSTX)** | HDMI section on the main board |
| Controllers | ESP32 dev board + BlueRetro on ports 1/4 | — | Integrated ESP32 + BlueRetro; ports 2/3 with QSB protection |
| Online play | Ethernet Enabler + AX88772, or restored native Wi-Fi | — | Same choice; adapter on the internal hub |
| Storage | USB drive on the rear port (hub) | — | Internal USB drive on a hub |
| microSD / Reset | SDRST kit | — | Passive microSD passthrough |
| Cooling | Noctua fan, fixed speed | — | PWM fan controlled by the RP2350B |

## Documentation

- [docs/phase1_existing_mods.md](docs/phase1_existing_mods.md) — Phase 1 build plan with existing mods
- [hardware/hdmi-mod/README.md](hardware/hdmi-mod/README.md) — Phase 2 open HDMI mod plan and milestones
- [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md) — Phase 3 all-in-one hardware specification and design guide (WIP)
- [docs/hardware_interface_risks.md](docs/hardware_interface_risks.md) — Interface map, risk register, and validation gates
- [docs/architecture.md](docs/architecture.md) — Decision log, prior-art survey of Wii Mini mods, block/power/pin diagrams, network options for online play, and order of work
- [docs/design_audit_and_diagrams.md](docs/design_audit_and_diagrams.md) — Historical 2026-12 audit (findings F1–F18 and their resolution)
- [TODO.md](TODO.md) — Tracked remaining work across hardware, firmware, software, and docs
- [hardware/main-pcb/README.md](hardware/main-pcb/README.md) — Phase 3 main PCB placeholder project and [bom.csv](hardware/main-pcb/bom.csv)
- [hardware/qsb/README.md](hardware/qsb/README.md) — Split 4-port QSB plan and [joybus-four-port-map.csv](hardware/qsb/joybus-four-port-map.csv)
- [hardware/mechanical/README.md](hardware/mechanical/README.md) — Internal 3D-printed mounting bracket concept (reuses DVD drive standoffs)
- [firmware/rp2350/README.md](firmware/rp2350/README.md) — RP2350 firmware: HDMI (Phase 2), housekeeping (Phase 3), and the fallback Joybus path with host tests
- [software/pi-zero/README.md](software/pi-zero/README.md) and [software/pi-zero/design.md](software/pi-zero/design.md) — Pi Zero 2 W software for the optional Stage 6 add-on and the fallback controller path

## Repository layout

```
docs/                Phase 1 plan, Phase 3 spec, architecture, risk register
hardware/hdmi-mod/   Phase 2 open HDMI mod (plan)
hardware/main-pcb/   Phase 3 KiCad project placeholder for the AIO main board
hardware/qsb/        Phase 3 split QSB documentation and proposed 4-port pin map
hardware/mechanical/ 3D-printed mounting bracket concept (DVD standoffs)
firmware/rp2350/     RP2350B firmware (HSTX test; fallback Joybus PIO + SPI protocol)
software/pi-zero/    Pi Zero 2 W services for the optional Stage 6 / fallback path
```

## Tooling

- KiCad 8 / 9
- Pico SDK 2.x (RP2350)
- Python 3.11+ / `uv` (Pi Zero 2 W software & tests)
- BlueRetro firmware for ESP32 (controllers)
- Raspberry Pi OS Lite (optional Stage 6 Pi Zero 2 W)

## Running host tests

```sh
python -m unittest discover -s software/pi-zero/tests -v

cc -std=c11 -Wall -Wextra -Werror -pedantic \
  -Ifirmware/rp2350/include \
  firmware/rp2350/src/controller_protocol.c \
  firmware/rp2350/src/joybus_report.c \
  firmware/rp2350/src/joybus_wire.c \
  firmware/rp2350/src/joybus_command.c \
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
- **Phase 1 build reports:** online play (Wiimmfi) over Ethernet Enabler + AX88772 on a Wii Mini, native Wi-Fi restores, BlueRetro wired to ports 1 and 4 (pins, power source, range inside the closed case), and the standby-off rail you used.
- **Phase 2 HDMI work:** `AVE-RVL` digital bus captures from a real Wii Mini, RP2350 Pico SDK builds, HSTX output tests on different displays, and HDMI audio.

Open an issue or pull request with measurements, photos, or improvements. Clearly label what was measured on real hardware versus proposed from documentation.

## Support

If you would like to support hardware prototyping, test boards, and development time, you can leave a tip on [Ko-fi](https://ko-fi.com/rafadono).

## Licensing

Hardware designs are licensed under CERN-OHL-S-2.0, software and firmware under MIT, and documentation under CC-BY-4.0. See [LICENSE](LICENSE) for scope and [LICENSES/](LICENSES/) for full texts. BlueRetro (Apache-2.0), used as the ESP32 controller firmware, is an external project: it is not included here and keeps its own license.

## Disclaimer

This project involves soldering to the Wii Mini motherboard and handling USB-C PD voltages up to 20 V. Proceed at your own risk. Not affiliated with Nintendo.
