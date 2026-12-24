# Wii Mini Unbound

> **Work in Progress (WIP) — Design & Prototyping Stage.**
> This repository is **not** ready to fabricate, solder, or install on a Wii Mini. The KiCad files are structural placeholders, no QSB artwork or PCB layout exists yet, and no design in this repo has been electrically verified on real console hardware.

Open-source All-in-One hardware mod concept for the Nintendo Wii Mini (`RVO-CPU-01`): a planned 4-layer KiCad PCB featuring USB-C PD, RP2350B HSTX HDMI, four Bluetooth controllers on the GameCube ports via an integrated BlueRetro (ESP32), AX88772 USB networking with optional Wi-Fi bridge, internal USB storage, and native microSD passthrough. A Pi Zero 2 W add-on (file access with the Wii off, remote management) is an optional later stage.

## Motivation

The Wii Mini is Nintendo's most stripped-down Wii revision—shipped without Wi-Fi, SD slot, GameCube ports, or component video—yet its core silicon still supports almost all of those capabilities. Community kits already restore several of them one at a time (Ethernet, Wi-Fi, SD, component video, GameCube ports 1 and 4). What does not exist yet is **digital HDMI for the Wii Mini**, or a single open board that integrates everything; that is this project's contribution ([prior-art survey](docs/architecture.md#2-prior-art-existing-wii-mini-mods-survey-2026-12)). **Wii Mini Unbound** exists to:

- **Modernize and improve the hardware:** Replace the bulky power brick, composite-only output, and missing I/O with USB-C PD, digital Mini-HDMI, wireless 4-player GameCube controller support, network file transfer to internal storage, and quiet active cooling in a clean, open-source package.
- **Build in stages of increasing complexity:** Rather than requiring an all-or-nothing jump into micro-soldering and 4-layer PCB design, the project is intentionally broken into independent stages—from off-the-shelf network and BlueRetro tests and benchtop RP2350 prototyping up to QSB reverse-engineering and full AIO board integration—so anyone can learn, test, or contribute at their own level.
- **Integrate only what needs integrating:** Power, video, and board integration are designed here because no existing product covers them together. Proven open projects and parts are reused inside that design: BlueRetro for Bluetooth controllers, a real AX88772 for networking, and vendor reference designs for the power stages. See [Design Principles](docs/wii_mini_aio_spec.md#design-principles-build-vs-reuse).
- **Have fun building open hardware:** Above all, this is a passion project for retro-gaming and embedded engineering—exploring what can be done when a community documents, experiments, and pushes neglected console hardware further just because it is fun to build.

## Current status

| Area | Status | Notes |
| --- | --- | --- |
| Architecture & spec | WIP (draft) | Documented in [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md); open risks tracked in [docs/hardware_interface_risks.md](docs/hardware_interface_risks.md); decisions, prior-art survey, and diagrams in [docs/architecture.md](docs/architecture.md); historical audit in [docs/design_audit_and_diagrams.md](docs/design_audit_and_diagrams.md) |
| KiCad schematics (`main-pcb`) | Placeholder only | Hierarchical sheet stubs exist; no symbols, wiring, footprints, or PCB layout |
| QSB (`hardware/qsb/`) | Docs / map only | Split `QSB-Video` + `QSB-IO` plan (`RVO-CPU-01` first); no schematic or PCB; P2/P3 motherboard pads unverified |
| Mechanical (`hardware/mechanical/`) | Concept only | 3D-printed bracket reusing DVD drive standoffs; no CAD model yet (community CAD help wanted) |
| Preliminary BOM | Specification only | Major ICs/connectors listed in [hardware/main-pcb/bom.csv](hardware/main-pcb/bom.csv); passives and final MPNs missing |
| Controllers (BlueRetro, Rev A) | Not yet tested | ESP32 + BlueRetro on a real Wii Mini is the Stage 2.0b gate that confirms this architecture |
| RP2350B firmware | Host-tested core | `hstx_colorbar` video test; fan/PD housekeeping not written; no AVE capture/genlock. The fallback Joybus path (protocol/report/wire/command C core, PIO program simulated cycle-by-cycle) is kept in case BlueRetro fails the gate. No target built with the Pico SDK yet |
| Pi Zero 2 W software (optional Stage 6 / fallback) | Host-tested core | Fail-closed storage policy, thermal fan-curve policy, guarded power/reset policy, config validator, NAT helper, SDL 4-port controller bridge; no hardware adapters |

## Planned architecture (Rev A, spec revision 3.0)

```mermaid
flowchart LR
  USBC["USB-C PD (60W, 20V/3A)"] --> PWR["STUSB4500 + 12V / 5.1V Bucks + 3.3V LDOs"]
  PWR --> WII["Wii Mini (RVO-CPU-01)"]
  PWR --> SYS["Main PCB + Peripherals"]

  WII -->|"FFC-1: AVE 1.8V YCbCr/I2S"| RP["RP2350B (HSTX HDMI + fan/PD housekeeping)"]
  RP -->|"Mini-HDMI 480p"| TV["Display"]

  PADS(("Bluetooth controllers")) -.-> ESP["ESP32 + BlueRetro<br/>(on only while the Wii is on)"]
  ESP -->|"FFC-2: Joybus P1-P4 (open-drain)"| WII

  WII -->|"USB (only host)"| HUB["USB2514B Hub"]
  HUB --> USB["Internal USB-A Storage"]
  HUB --> NET["AX88772 adapter (+ optional Wi-Fi bridge)"]
  HUB -.-> EXP["J11: optional Stage 6 Pi add-on"]
  WII -->|"FFC-2: passive passthrough"| SD["microSD Slot"]
```

The controller path is confirmed at the Stage 2.0b gate, after BlueRetro is tested on a real Wii Mini. If it fails, the project's own RP2350B Joybus firmware (already host-tested) is the fallback.

## Planned features (Rev A baseline)

| Subsystem | Implementation | Status |
| --- | --- | --- |
| Power | USB-C PD 60 W (20 V / 3 A, 15 V / 3 A fallback, `STUSB4500`), 12 V / 5.1 V bucks (`TPS54560B`), 3.3 V LDO (`LDL1117S33R`) | Spec only; estimated ≈44 W input, unmeasured |
| Video / Audio | Mini-HDMI 480p via `RP2350B` HSTX, digital YCbCr + I2S tap from `AVE-RVL` | No HDMI mod exists for the Wii Mini yet; feasibility on real hardware is the first Stage 2 milestone (2.0a). Color-bar prototype code only |
| Controllers | GameCube controller ports driven by BlueRetro (open source) on an `ESP32-WROOM-32UE`: ports 1 and 4 baseline, ports 2 and 3 optional (no protection on the motherboard; the QSB adds it) | Stage 2.0b gate pending; P2/P3 pads unverified |
| Networking (online play) | **E:** AX88772 adapter on hub `DN4` + Ethernet Enabler + optional Wi-Fi bridge, or **W:** restored native Wii Wi-Fi card. Chosen at the Stage 1 gate by testing Wiimmfi | Stage 1 test pending |
| Storage | Internal USB-A (`USB2514B` hub, Wii-hosted); file transfer with a homebrew FTP server on the Wii | Stage 1 test pending; access with the Wii off is the optional Stage 6 |
| Misc | Native microSD passthrough, PWM fan + `TMP102` on the RP2350B, SWD header | Spec only |
| Optional Stage 6 | Pi Zero 2 W add-on on expansion header `J11`: file access with the Wii off, remote Power/Reset | Host-tested Pi software exists; no add-on design |

## Documentation

- [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md) — Full hardware specification and design guide (WIP)
- [docs/hardware_interface_risks.md](docs/hardware_interface_risks.md) — Interface map, risk register, and validation gates
- [docs/architecture.md](docs/architecture.md) — Decision log, prior-art survey of Wii Mini mods, block/power/pin diagrams, network options for online play, and order of work
- [docs/design_audit_and_diagrams.md](docs/design_audit_and_diagrams.md) — Historical 2026-12 audit (findings F1–F18 and their resolution)
- [TODO.md](TODO.md) — Tracked remaining work across hardware, firmware, software, and docs
- [hardware/main-pcb/README.md](hardware/main-pcb/README.md) — Main PCB placeholder project and [bom.csv](hardware/main-pcb/bom.csv)
- [hardware/qsb/README.md](hardware/qsb/README.md) — Split 4-port QSB plan and [joybus-four-port-map.csv](hardware/qsb/joybus-four-port-map.csv)
- [hardware/mechanical/README.md](hardware/mechanical/README.md) — Internal 3D-printed mounting bracket concept (reuses DVD drive standoffs)
- [firmware/rp2350/README.md](firmware/rp2350/README.md) — RP2350B firmware (video, housekeeping) and the fallback Joybus path with host tests
- [software/pi-zero/README.md](software/pi-zero/README.md) and [software/pi-zero/design.md](software/pi-zero/design.md) — Pi Zero 2 W software for the optional Stage 6 add-on and the fallback controller path

## Repository layout

```
docs/                Specifications, risk register, design notes
hardware/main-pcb/   KiCad project placeholder for the AIO main board
hardware/qsb/        Split QSB documentation and proposed 4-port pin map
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
- **Bench testing:** Empirical validation of real `AX88772` adapters (and silicon revisions) through a USB hub on a real Wii Mini, BlueRetro on a Wii Mini (all four ports, latency, range inside the closed case), homebrew FTP to USB storage, RP2350B Pico SDK builds, logic-analyzer Joybus captures, and AVE video/audio capture.

Open an issue or pull request with measurements, photos, or improvements. Clearly label what was measured on real hardware versus proposed from documentation.

## Support

If you would like to support hardware prototyping, test boards, and development time, you can leave a tip on [Ko-fi](https://ko-fi.com/rafadono).

## Licensing

Hardware designs are licensed under CERN-OHL-S-2.0, software and firmware under MIT, and documentation under CC-BY-4.0. See [LICENSE](LICENSE) for scope and [LICENSES/](LICENSES/) for full texts. BlueRetro (Apache-2.0), used as the ESP32 controller firmware, is an external project: it is not included here and keeps its own license.

## Disclaimer

This project involves soldering to the Wii Mini motherboard and handling USB-C PD voltages up to 20 V. Proceed at your own risk. Not affiliated with Nintendo.
