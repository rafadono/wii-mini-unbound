# Wii Mini Unbound

Open-source All-in-One hardware mod for the Nintendo Wii Mini (`RVO-CPU-01`): a 4-layer KiCad PCB featuring USB-C PD, RP2350B HSTX HDMI, GameCube Joybus, Pi Zero 2 W Wi-Fi/SFTP, internal USB storage, and microSD.

> Status: early design phase (Rev A). Nothing here is ready to build yet.

## Features (Rev A baseline)

| Subsystem | Implementation |
| --- | --- |
| Power | USB-C PD 100 W target (20 V / 5 A, `STUSB4500`), 12 V / 5.1 V bucks (`TPS54560B`), 3.3 V LDO |
| Video / Audio | Mini-HDMI 480p via `RP2350B` HSTX, digital YCbCr + I2S tap from `AVE-RVL` |
| Controllers | 2x GameCube ports (1 and 4, Joybus) + Bluetooth controllers via Pi Zero 2 W |
| Networking | Pi Zero 2 W USB-Ethernet gadget with Wi-Fi forwarding; AX88772 and bridge compatibility are unverified |
| Storage | Internal USB-A (hub `USB2514B`), SFTP/Samba access when the Wii is off |
| Misc | Native microSD passthrough, remote Power/Reset, SWD, PWM fan control |

Full specification: [docs/wii_mini_aio_spec.md](docs/wii_mini_aio_spec.md)

Hardware planning: [interface risks and validation gates](docs/hardware_interface_risks.md) · [preliminary main-board BOM](hardware/main-pcb/bom.csv)

## Licensing

Hardware designs are licensed under CERN-OHL-S-2.0, software and firmware under MIT, and documentation under CC-BY-4.0. See [LICENSE](LICENSE) for the scope and [LICENSES/](LICENSES/) for the full texts.

## Repository layout

```
docs/                Specifications, design notes, install guides
hardware/main-pcb/   KiCad project for the AIO main board
hardware/qsb/        KiCad project for the Quick Solder Board
firmware/rp2350/     RP2350B firmware (HDMI, Joybus, PD/fan control)
software/pi-zero/    Pi Zero 2 W services (Wi-Fi bridge, SFTP, Bluetooth)
```

## Tooling

- KiCad 8 / 9
- Pico SDK 2.x (RP2350)
- Raspberry Pi OS Lite (Pi Zero 2 W)

## Disclaimer

This project involves soldering to the Wii Mini motherboard and handling USB-C PD voltages up to 20 V. Proceed at your own risk. Not affiliated with Nintendo.
