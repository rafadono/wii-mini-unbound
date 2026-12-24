# Architecture and Decisions (living reference)

Status: design reference for the three-phase plan (spec revision 4.0 for Phase 3). Nothing here is verified on hardware unless stated. Phase plans: [Phase 1, existing mods](phase1_existing_mods.md), [Phase 2, open HDMI mod](../hardware/hdmi-mod/README.md), and the [Phase 3 all-in-one specification](wii_mini_aio_spec.md) with the detailed schematics, BOM, and roadmap; this page holds the decisions, the prior-art survey, and the reference diagrams. The historical audit (findings F1–F18) is in [design_audit_and_diagrams.md](design_audit_and_diagrams.md).

## 1. Decision log

| # | Date | Decision | Status | Why |
| --- | --- | --- | --- | --- |
| D1 | 2026-12-24 | Custom power tree from vendor reference designs (`STUSB4500`, `TPS54560B`); existing Wii USB-C boards used only on the bench | Decided | Those boards supply only the console's 12 V. This design needs ≈38 W across 12 V, 5.1 V, and 3.3 V plus power sense |
| D2 | 2026-12-24 | Controllers: BlueRetro on an integrated `ESP32-WROOM-32UE` | Pending Stage 2 gate | Open source, mature, broad controller support. Fallback: RP2350B Joybus firmware in this repository |
| D3 | 2026-12-24 | Rev A has no Pi Zero 2 W; it becomes an optional Stage 6 add-on | Decided | Removes dual-role USB switching, the largest risk. Losses: file access with the Wii off, remote power |
| D4 | 2026-12-24 | Network path chosen for **online play** at the Stage 1 gate: Ethernet (AX88772) or restored native Wi-Fi | Pending Stage 1 gate | Section 5 |
| D5 | 2026-12-24 | HDMI feasibility on a real Wii Mini is the first Stage 2 milestone | Decided | No HDMI mod exists for the Wii Mini (Section 2); it is the project's main novelty and its largest technical unknown |
| D6 | 2026-12-24 | GameCube ports 1 and 4 are the baseline; ports 2 and 3 are optional after measurement, with protection on the QSB | Decided | Community guide: ports 2 and 3 "lack safety circuits and thus should not be used" as-is |
| D7 | 2026-12-24 | picoAVE (GPL-3.0) is a reference, not copied code | Decided | Copying it would make that firmware GPL-3.0 instead of MIT. If code is ever adapted, those files carry GPL-3.0 (see `LICENSE`) |
| D9 | 2026-12-24 | Reuse abzman's Unlicense 4-port ESD board design for GameCube port protection; use TAPR-OHL projects (miniGCii, miniRGBii) as references only | Decided | Unlicense allows copying into this CERN-OHL-S project; TAPR OHL has its own reciprocal terms, so those designs are not copied |
| D8 | 2026-12-24 | Three phases: Phase 1 existing mods, Phase 2 open HDMI mod, Phase 3 all-in-one (optional) | Decided | Existing kits already cover 80–90 % of the goals; the only missing piece is HDMI. Integration mainly adds tidiness, so it comes last and only if still wanted |

## 2. Prior art: existing Wii Mini mods (survey 2026-12)

| Function | Existing solution | Relation to this project |
| --- | --- | --- |
| Homebrew | BlueBomb (Fullmetal5) | Used as-is (Stage 1) |
| Wired network | Ethernet Enabler (Fullmetal5) + AX88772 USB adapter | Used as-is; online play to be verified (Section 5) |
| Wi-Fi | webhdx Wi-Fi kit / [wiimini.hacks.guide Wi-Fi guide](https://wiimini.hacks.guide/wifi): restores the Wii Wi-Fi card, its 20-pin connector, and missing passives; needs the Wiini SD patcher and the original System Menu 4.3 with IOS 36/58/80 | Candidate network path (Section 5); motherboard-level mod, independent of the AIO board |
| microSD + Reset | webhdx SDRST kit or generic wiring to test points | Integrated as passive microSD passthrough |
| Component 480p | miniRGBii (open KiCad, TAPR OHL; jobfeikens and Devnol), taps the `AVE-RVL` analog outputs; its KiCad board is a mechanical reference for mounting near the `AVE-RVL` | Superseded by digital HDMI if D5 succeeds; fallback otherwise |
| GameCube ports | Test pads for ports 1/4 and memory card 1; ports 2/3 lack protection. **miniGCii** (Devnol, TAPR OHL): two wired ports on 3.5 mm TRRS jacks (tip 5 V rumble, ring1 3.3 V, ring2 data, sleeve GND). **abzman/wii-mini-boards** (Evan Allen, Unlicense): a **4-port GameCube ESD board for the Wii Mini** (two Würth WE-TVS `824014` TVS arrays plus filter capacitors) | Driven by BlueRetro (D2). The abzman board is the reference protection for all four ports (D6) and can be used as-is in Phase 1 |
| GameCube memory cards | abzman memory-card breakout (Wii pinout, two slots, TVS-protected) | Optional; Nintendont already emulates memory cards on USB/SD |
| USB protection | abzman Wii Mini USB ESD board (USB-A, WE-TVS `824014`, `DLW31SN900SQ2L` common-mode choke, ferrite) | Reference for the Phase 3 external USB port |
| USB-C power | Wii USB-C PD boards (12/15 V) for the console only | Bench tool only (D1) |
| BlueRetro internal | Commercial internal boards for the **GameCube**; nothing documented for the Wii Mini | Integrated on the main PCB |
| HDMI | AVE-HDMI and Wii Dual exclude the Wii Mini; picoAVE (RP2040, GPL-3.0) and GCVideo target the regular Wii | **No Wii Mini HDMI mod known.** This project's main novelty (D5) |

**What is new here:** digital HDMI on the Wii Mini (Phase 2). Integrating power, video, four Bluetooth controllers, network, storage, and cooling on one open board (Phase 3) is new as a package but adds little function over the separate kits, which is why it is optional (D8).

**What was dropped from the first concept:** Wi-Fi through the Pi (replaced by D4), file access with the Wii off and remote power (Stage 6), and the project's own Joybus firmware as the main path (now the fallback).

## 3. System block diagram

```mermaid
flowchart LR
  subgraph IN["Power input"]
    USBC["USB-C J1"] --> PD["STUSB4500<br/>PDO 20V/3A, 15V/3A"]
    PD --> LS["Q1/Q2 back-to-back PMOS"]
  end
  LS -->|VBUS_SW 15–20 V| B12["U2 TPS54560B<br/>12 V"]
  LS -->|VBUS_SW| B5["U3 TPS54560B<br/>5.1 V"]
  B5 --> LDO["U5 LDL1117<br/>3V3_LOG"]
  B5 --> BTLDO["U27 AP2112K<br/>3V3_BT (EN = Wii on)"]

  B12 -->|"12V_WII (XT30, 18 AWG)"| WII["Wii Mini RVO-CPU-01"]

  subgraph AIO["AIO main PCB"]
    RP["RP2350B<br/>AVE capture + HSTX + fan/PD/hub housekeeping"]
    ESP["ESP32-WROOM-32UE<br/>BlueRetro firmware"]
    HUB["USB2514B hub<br/>(Wii is the only host)"]
    EXP["J11 expansion header (DNP)<br/>optional Stage 6 Pi add-on"]
  end
  BTLDO --> ESP

  WII -->|"FFC-1: AVE 1.8 V YCbCr + I2S"| LVL["74AVC16T245"] --> RP
  RP -->|"HSTX TMDS + 5V pin 18"| HDMI["Mini-HDMI J2"]
  ESP <-->|"FFC-2: Joybus P1–P4<br/>open-drain, console pull-up only"| WII
  PADS(("BT controllers")) -.-> ESP
  WII -->|"FFC-2: USB D±"| HUB
  HUB --> J3["J3 internal USB drive"]
  HUB --> J5["J5 external USB-A"]
  HUB -->|"DN4"| NET["AX88772 adapter (+ optional Wi-Fi bridge)"]
  HUB -.->|"DN1 spare"| EXP
  WII -->|"FFC-2: SD passthrough"| SD["microSD J4"]
  WII -->|"WII_3V3_SENSE"| BTLDO
  WII -->|"WII_3V3_SENSE"| HUB
  WII -->|"WII_3V3_SENSE"| RP
```

## 4. Power tree and estimated budget

```text
USB-C PD (request 20 V / 3 A, fallback 15 V / 3 A; 5 V only => UVLO holds 12 V rail off)
 │
 ├─ SMBJ22A TVS, ≤10 µF before load switch
 └─ Q1/Q2 ─ VBUS_SW (15–20 V)
      ├─ U2 TPS54560B 500 kHz ─ 12V_WII ── R_ISO1 ── XT30 ── Wii DC-IN pads (keeps factory fuse)
      └─ U3 TPS54560B 500 kHz ─ 5V1_SYS ── R_ISO2 ─┬─ Fan (constant 5 V, PWM open-drain)
                                                   ├─ J3 internal USB (100 µF local)
                                                   ├─ J9 AX88772 adapter
                                                   ├─ U6 TPS2553 1.5 A ─ J5 external USB
                                                   ├─ HDMI pin 18 +5 V (polyfuse)
                                                   ├─ J11 expansion (DNP, Stage 6)
                                                   ├─ U27 AP2112K (EN = WII_3V3_SENSE) ─ 3V3_BT ─ ESP32
                                                   └─ U5 LDL1117 ─ 3V3_LOG ─ RP2350B, W25Q128,
                                                                             USB2514B, 74AVC VCCB, TMP102
```

| Load | Rail | Estimate | Note |
| --- | --- | ---: | --- |
| Wii Mini (no DVD) | 12 V | 24 W | Spec upper bound; measure in Stage 5 |
| Internal USB flash drive | 5.1 V | 2.5 W | 0.5 A USB 2.0 max |
| External USB-A (eFuse limit) | 5.1 V | 7.5 W | 1.5 A worst case |
| AX88772 USB-Ethernet adapter | 5.1 V | 1.0 W | ~0.2 A |
| ESP32 (BlueRetro) via `U27` | 5.1 V | 0.8 W | Average ~0.15 A; radio peaks ~0.5 A |
| Fan NF-A4x10 5V PWM | 5.1 V | 0.3 W | |
| HDMI pin 18 | 5.1 V | 0.3 W | ≥55 mA to the display |
| 3.3 V rail (RP2350B, hub, flash, translator) via LDO | 5.1 V | 1.5 W | ~0.3 A; LDO dissipates ~0.55 W |
| **Total output** | | **≈38 W** | Optional Stage 6 Pi: +3 W |
| **Input at ~88 % converter efficiency** | | **≈43 W** | 60 W PD contract gives ~40 % margin |

## 5. Network for online play

The goal is **online play** (Wiimmfi for Nintendo WFC games such as Mario Kart Wii; WiiLink for WiiConnect24 services), not only internet access for homebrew.

### 5.1 What the Wii Mini can use

- **USB Wi-Fi dongles:** no. The Wii's only USB network driver is for the ASIX AX88772 (Nintendo RVL-015 LAN adapter).
- **AX88772 adapter + Ethernet Enabler:** wired internet works on the Mini; the tool injects a wired connection into the system settings (permanent NAND change; back up first). Games reach the network through the IOS socket layer whichever interface is configured, so Wiimmfi *should* work, but the community sources disagree: one guide says online services need the Wi-Fi card and the original Wii System Menu. **Stage 1 test decides.**
- **Restored native Wi-Fi:** the motherboard still has the pads. The documented mod adds the Wii Wi-Fi card (salvaged from a broken Wii or bought used), a 20-pin Molex `0529910208` connector, about seven passives (0402/0603), two 2.4 GHz U.FL antennas, the Wiini SD patcher, and the original System Menu 4.3 with IOS 36/58/80. The guide reports Wiimmfi and RiiConnect24 working afterwards. Warnings from the guide: installing the original Wii IOS without the card or the patch **bricks the console**, and the software page is marked "in progress, do not use yet".

### 5.2 Options

| | E: AX88772 + Ethernet-side bridge | W: restored native Wi-Fi |
| --- | --- | --- |
| Online play | To verify in Stage 1 | Reported working (Wiimmfi, RiiConnect24) |
| Integrated in the console | Adapter inside; Wi-Fi needs a travel router outside, or a later ESP32 + PHY bridge | Yes, fully internal |
| Parts | AX88772 adapter (~USD 5–10) + router | Used Wii Wi-Fi card + connector + passives + antennas |
| Proprietary parts | AX88772 silicon | Wii Wi-Fi card (as proprietary as the console) |
| Difficulty and risk | Low; no soldering | Fine 0402 soldering on the motherboard; System Menu change with brick risk; software still in progress |
| Uses a hub port | Yes (`DN4`) | No (frees `DN4`) |
| Same behaviour as a regular Wii | No (wired config injected) | Yes |

**Recommendation.** Run the cheap Stage 1 test first: AX88772 + Ethernet Enabler + Wiimmfi patch (Priiloader or USB Loader GX) with Mario Kart Wii. If online play works, keep E (simplest; Wi-Fi via an external bridge). If it does not, or if fully internal Wi-Fi matters more than simplicity, choose W. In both cases the AIO board keeps `J9` on `DN4` (cheap, harmless) and the mechanical design reserves space for the Wi-Fi card and two antennas.

### 5.3 Can the Wi-Fi card be emulated (FPGA or microcontroller)?

Technically possible, not worth it. The Wii's IOS drives the original card as an SDIO device: it loads the card's own firmware and speaks a vendor-specific SDIO protocol. An FPGA or microcontroller would have to reproduce that chip's behaviour closely enough for an unmodified IOS driver, then bridge to a real radio. That is a large reverse-engineering project with no public groundwork, to replace a used part that costs a few dollars. The same reasoning applies to emulating the AX88772 (the dropped Pi gadget idea). Online play is reached faster with E or W.

### 5.4 Earlier comparison

The Pi USB-gadget option (emulating the AX88772 from a Pi) is now a Stage 6 research track only; its drawbacks are listed in the historical audit.

## 6. Pin maps

### 6.1 RP2350B (QFN-80), Rev A board

| GPIO | Function | Source |
| --- | --- | --- |
| 0–7 | AVE D0–D7 (via 74AVC16T245) | Spec |
| 8 | AVE CSYNC | Spec |
| 9 / 10 / 11 | I2S BCLK / LRCLK / DATA | Spec |
| 12–19 | HSTX TMDS (8× 240 Ω) | Spec |
| 20 | AVE VCLK (`CLOCK_GPIN0`) | Spec |
| 21 | AVE_AUX (FFC-1 pin 21) | Spec |
| 22 | HDMI HPD (divider) | Spec |
| 23 | HDMI +5 V enable (optional) | Proposed |
| 24 / 25 | DDC SDA / SCL (I2C0, BSS138 shifters) | Spec |
| 26 / 27 | SYS I2C SDA / SCL: STUSB4500 0x28, TMP102 0x48, Si5351A 0x60 | Spec 3.0 |
| 28 | Fan PWM (inverted by BSS138) | Spec 3.0 |
| 29 | Fan tach | Spec 3.0 |
| 30 | STUSB4500 `ALERT#` | Spec 3.0 |
| 31 | USB2514B `RESET_N` | Spec 3.0 |
| 32 / 33 | Spare, to `J11` | Spec 3.0 |
| 36 | `WII_3V3_SENSE` input | Spec |
| 34–35, 37–47 | Free (40–47 have ADC) | |

The fallback Joybus path (Rev 2.3) used GPIO28–31 for Joybus and GPIO32–35 for SPI; see `firmware/rp2350/rp2350b-four-port.cmake`.

### 6.2 ESP32-WROOM-32UE (BlueRetro)

| Signal | Connection | Note |
| --- | --- | --- |
| Joybus P1–P4 | FFC-2 pins 13, 21, 22, 14 via 100 Ω + ESD | ESP32 GPIOs per BlueRetro hardware docs (TBD); avoid strapping pins |
| 3V3 | `3V3_BT` from `U27` | On only while `WII_3V3_SENSE` is high |
| EN / IO0 / TXD0 / RXD0 | `J13` programming header + EN/BOOT switches | |
| Pairing button, LED | Per BlueRetro hardware docs | Reachable from outside the case or via BlueRetro web config |
| Antenna | U.FL to `ANT1` | Near a vent, away from the RF shield |

### 6.3 FFC-2 (24-pin, 0.5 mm)

| Pin | Signal | Pin | Signal |
| ---: | --- | ---: | --- |
| 1 | GND | 13 | GC_DATA_P1 |
| 2 | WII_USB_DP | 14 | GC_DATA_P4 |
| 3 | WII_USB_DM | 15 | GND |
| 4 | GND | 16 | WII_PWR_BTN |
| 5 | SD_CLK | 17 | WII_RST_BTN |
| 6 | SD_CMD | 18 | WII_3V3_SENSE |
| 7–10 | SD_D0–D3 | 19 | 3V3_WII |
| 11 | GND | 20 | GND |
| 12 | SD_CD | 21 / 22 | GC_DATA_P2 / P3 |
| | | 23 / 24 | GND |

Note: USB D+/D− sit next to GND only on one side (pins 1 and 4). If the FFC length causes errors, use the twisted-pair fallback already described in the QSB README.

## 7. USB topology

Rev A: the Wii is the only USB host. The hub's `VBUS_DET` follows `WII_3V3_SENSE`, so the hub attaches when the Wii is on and detaches when it is off. No role switching exists on the main board.

The dual-role state table (Wii host vs. Pi host, interlock, power-button hazard) now applies only to the optional Stage 6 add-on; see spec revision 2.3 in git history for the original table.

## 8. Joybus: one port, electrical and wire format

```text
 Wii Mini (console = host)       QSB-IO                 AIO board
 ┌───────────────────────┐   ┌──────────────┐ FFC-2 ┌──────────────────────────────┐
 │ Hollywood GPIO ──┬────┼───┼─ 100 Ω ─ ESD ┼───────┼─ ESD ─ 100 Ω ─ ESP32 GPIO     │
 │                  │    │   │ (at the pad) │       │         (BlueRetro)          │
 │  console pull-up └ Rp ┤   └──────────────┘       │ NO pull-up to 3V3_LOG (F5)   │
 │  (3.3 V Wii rail)     │                          │ ESP32 off when Wii off (U27) │
 └───────────────────────┘                          └──────────────────────────────┘

 Bit cell = 4 µs, line idles high, device drives low only (open-drain):
   "0": ‾‾\___________/‾‾   3 µs low, 1 µs high
   "1": ‾‾\___/‾‾‾‾‾‾‾‾‾‾   1 µs low, 3 µs high
 Command: N × 8 data bits (MSB first) + 1 stop bit ("1"). No per-byte framing bit (F1, F2).
 Ports 2 and 3 have no protection parts on the Wii Mini motherboard: the QSB must add the
 series resistor and ESD clamp right at the pad (Section 1, D6).
 Poll 0x40 0x03 0x00 → reply 8 bytes + stop:
   byte0: 0 0 Orig Start Y X B A      byte1: 1 L R Z Up Down Right Left   (F3)
   byte2..7: StickX StickY CX CY TrigL TrigR
```

## 9. Order of work

1. **Phase 1 recon:** open the Wii Mini, confirm `RVO-CPU-01`, take scaled photos, identify a supply that is off in standby, and locate the port 1/4 pads.
2. **Phase 1 network test:** softmod and NAND backup; AX88772 + Ethernet Enabler + Wiimmfi test with Mario Kart Wii. Decide D4.
3. **Phase 2 H0–H1:** HSTX colour bars on a Pico 2, then the real Wii Mini's `AVE-RVL` digital bus to HDMI (go/no-go for D5).
4. **Phase 1 remaining mods:** SDRST, miniRGBii, BlueRetro on ports 1/4 (decides D2), USB-C, fan.
5. **Phase 2 H2–H5:** stable video, audio, small board, installation guide.
6. **Phase 3 (optional):** QSB and main PCB per the specification, reusing the Phase 2 HDMI design and the Phase 1 measurements.

## 10. Sources (prior-art survey, 2026-12)

- [Wii Mini hacks guide: Pick a Pimp](https://wiimini.hacks.guide/pick-a-pimp) (mod list, port 2/3 warning, online-service note)
- [Wii Mini hacks guide: Wi-Fi restore](https://wiimini.hacks.guide/wifi) (parts list, Wiini SD patcher, brick warning)
- [miniRGBii](https://wiimini.hacks.guide/miniRGBii)
- [RetroRGB: webhdx Wi-Fi and SD kits for the Wii Mini](https://www.retrorgb.com/?p=35263)
- [Ethernet Enabler (WiiBrew)](https://wiibrew.org/wiki/Ethernet_Enabler) and [Wii Mini Ethernet guide](https://wiiexpertise.github.io/wiiminiethernet)
- [Restoring Wii functionality on vWii and Wii Mini (2025)](https://hackmd.io/@Ingunar/2Wii)
- [Hackaday: Wii Mini](https://hackaday.com/tag/wii-mini/)
- [picoAVE](https://github.com/xtreme8000/picoAVE), [Wii Dual](https://consolemods.org/wiki/Wii:Wii_Dual), [Adding HDMI to the Nintendo Wii (2025)](https://ctrl-alt-rees.com/2025-04-11-adding-hdmi-to-the-nintendo-wii.html)
- [Wiimmfi setup (wii.hacks.guide)](https://wii.hacks.guide/nintendowfc)
- [BlueRetro internal adapter for GameCube](https://8bitmods.com/internal-bluetooth-blueretro-adapter-for-gamecube)
- [Wii-Mini-Hacking on GitHub](https://github.com/Wii-Mini-Hacking): miniRGBii, miniGCii, wiini-sd-patcher, Pimp-My-mini guide sources
- [abzman/wii-mini-boards](https://github.com/abzman/wii-mini-boards): 4-port GameCube ESD board, memory-card breakout, USB ESD board (Unlicense)
