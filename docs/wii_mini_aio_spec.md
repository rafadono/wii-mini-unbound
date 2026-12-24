# Nintendo Wii Mini (RVO-CPU-01) All-in-One (AIO) Hardware Specification & KiCad Design Guide (Phase 3, optional)

> **Status: Work in Progress (WIP) — Design Baseline Only.**
> Do not fabricate or solder from this document yet. No motherboard pads, schematics, PCB layouts, or power budgets have been verified on real Wii Mini hardware. See [hardware_interface_risks.md](hardware_interface_risks.md) and [TODO.md](../TODO.md) for open validation gates.

**Document Revision:** 4.0 (2026-12-24: this document now specifies the optional **Phase 3** all-in-one board. Phase 1 uses existing mods ([phase1_existing_mods.md](phase1_existing_mods.md)); Phase 2 is the open HDMI mod ([hardware/hdmi-mod](../hardware/hdmi-mod/README.md)), whose design this board absorbs. Revision 3.1 content is unchanged otherwise. Decisions: [architecture.md](architecture.md). Historical audit: [design_audit_and_diagrams.md](design_audit_and_diagrams.md))
**Target Platform:** Nintendo Wii Mini `RVO-CPU-01` motherboard (`RVO-CPU-10` deferred to separate QSB variants)
**Target Manufacturing Standard:** IPC-2221B, IPC-2152, IPC-7351B/C, IPC-A-610 Class 2
**Assembly Strategy:** Turnkey SMT PCBA (JLCPCB / PCBWay) for all QFNs, the ESP32 module, and passives; hand-solder through-hole headers and the QSB.
**EDA Target:** KiCad 8 / KiCad 9

## 1. Executive Summary & System Scope

This document defines the complete, streamlined electrical, mechanical, thermal, and PCB layout specification for a custom **All-in-One (AIO) Modernization PCB** and companion **Quick Solder Board (QSB)** for the Nintendo Wii Mini. All high-risk/redundant complexity has been eliminated to produce a single-person-buildable, turnkey-PCBA-ready design.

### Included Subsystems (Streamlined Rev A Baseline)

1. **Unified USB-C Power Delivery (60W / 20V 3A design target):** Autonomous PD negotiation (`STUSB4500`, PDO3 = 20 V / 3 A, PDO2 = 15 V / 3 A) feeding **two identical single-chip buck converters** (`TPS54560BDDAR`: 12V rail for the Wii Mini and 5.1V rail for peripherals) plus a low-noise 3.3V LDO (`LDL1117S33R`). The estimated simultaneous load is ≈38 W output / ≈43 W input (budget in [architecture.md §4](architecture.md#4-power-tree-and-estimated-budget)), so any 45–65 W USB-C PD charger and a standard 3 A cable suffice; no 5 A e-marked cable is required. Do not request a current higher than the source advertises: the STUSB4500 would fall back to 5 V and the UVLO would keep the Wii off. Measure the real budget in Stage 5.

2. **Digital Video & Audio (Mini-HDMI 480p):** `RP2350B` (video and board housekeeping only) capturing 1.8V digital YCbCr + I2S from the `AVE-RVL` encoder and outputting native TMDS via the hardware `HSTX` peripheral. HDMI audio requires TERC4 data-island encoding, which is not implemented yet (the current HSTX target is DVI, video only). Because analog audio is otherwise excluded, keep an audio fallback footprint (see Sheet 3) until HDMI audio passes its Stage 2 gate. **No HDMI mod is known for the Wii Mini** (AVE-HDMI and Wii Dual exclude it; picoAVE targets the regular Wii), so the digital tap is unproven on this console and is the first Stage 2 milestone (2.0a). picoAVE (GPL-3.0) is used as a technical reference only; adapting its code would make that firmware GPL-3.0.

3. **4x GameCube Controller Compatibility (Joybus):** An `ESP32-WROOM-32UE` module on the main PCB runs the open-source **BlueRetro** firmware (Apache-2.0), which pairs Bluetooth controllers (DualSense, Switch Pro, Xbox, 8BitDo, and others) and drives the four Joybus lines directly. The ESP32 is powered only while the Wii is on. FFC-2 carries the four lines (24 circuits). **Baseline: ports 1 and 4** (documented test pads). **Ports 2 and 3 are optional:** the community guide warns they "lack safety circuits and thus should not be used" as-is, so the QSB adds a series resistor and ESD clamp at each pad, and they are enabled only after the pads are identified and measured. The QSB routing is not yet verified or manufacturing-ready. **Gate:** BlueRetro must pass the Stage 2.0b test on a real Wii Mini (ports, latency, antenna inside the closed case). If it fails, the fallback is the project's own RP2350B Joybus firmware fed by an optional controller source (see Section 7, Stage 2.0b).

4. **Networking for Online Play:** The goal is online play (Wiimmfi, WiiLink), not only homebrew internet. Two paths, chosen at the **Stage 1 gate** ([architecture.md §5](architecture.md#5-network-for-online-play)):
   * **E — Ethernet:** a real AX88772-family adapter on hub port `DN4` with Ethernet Enabler (the Wii's only USB network driver; USB Wi-Fi dongles are not supported), plus an Ethernet-side Wi-Fi client bridge (travel router, or a later ESP32 + RMII PHY bridge). Simplest; whether Wiimmfi works on the Mini this way must be verified.
   * **W — Restored native Wi-Fi:** the documented Wii Mini Wi-Fi mod (original Wii Wi-Fi card, 20-pin connector, missing passives, two U.FL antennas, Wiini SD patcher, original System Menu 4.3 with IOS 36/58/80). Fully internal and reported to work with Wiimmfi and RiiConnect24; needs fine soldering on the motherboard and carries System Menu brick risk. It is a motherboard-level mod: the AIO board only reserves space and antenna paths.

   Emulating the Wi-Fi card (FPGA or microcontroller) or the AX88772 (Pi gadget) is not planned: a large reverse-engineering effort to replace parts that cost a few dollars. The Pi gadget remains a Stage 6 research track only.

5. **Internal Low-Profile USB Storage:** 4-port High-Speed USB 2.0 hub (`USB2514B`), always hosted by the Wii, with an internal USB-A port for a low-profile 256GB/512GB USB flash drive (e.g., Samsung FIT Plus). Files are transferred over the network by a homebrew FTP server running on the Wii itself (e.g., ftpii; *verify* USB storage support on the Wii Mini) or by removing the drive. File access while the Wii is off is an optional Stage 6 feature.

6. **Native Passive microSD & Noctua Cooling:** Direct passthrough to the Wii Mini's native SD controller, and Noctua 5V PWM fan control by the `RP2350B` (`TMP102` sensor, tachometer, fail-safe full speed).

### Design Principles (Build vs. Reuse)

1. **Integrate what only exists because of integration.** The system power tree, Joybus emulation, HSTX video, USB role switching, and the safety interlocks are designed in this project, because no existing product covers them together. Off-the-shelf USB-C power boards for the Wii supply only the console; they do not provide the 5.1 V / 3.3 V rails for the hub, Pi, storage, and fan, nor power-sense, the USB-mux interlock, the power-button guard, or back-powering protection.
2. **Reuse proven building blocks inside that design.** Follow manufacturer reference designs for the `STUSB4500` and `TPS54560B` (layout and component values) instead of inventing converters. Use standard parts where the problem is generic: a real `AX88772` for networking, a commodity USB flash drive, and a stock Noctua fan.
3. **Reuse open projects; use the rest as references.** BlueRetro (controllers), Ethernet Enabler, and the community Wi-Fi restore are used as they are. picoAVE and miniRGBii are technical references for the video tap. A USB-C PD trigger board or a current-limited lab supply powers early bench stages before the custom power board exists. See the prior-art survey in [architecture.md §2](architecture.md#2-prior-art-existing-wii-mini-mods-survey-2026-12).
4. **Open first.** Prefer open-source software and documented parts. Unavoidable closed parts are the ESP32 radio libraries (BlueRetro itself is open source), the AX88772 silicon, and the console itself.
5. **Each component must earn its place.** Rev A drops the Pi Zero 2 W: BlueRetro covers the controllers, the RP2350B covers the fan, and a Wii homebrew FTP server covers file transfer. Removing the Pi also removes the dual-role USB switching (two muxes, interlock, power-button guard, `VBUS_DET` selection), the largest source of risk in the earlier design. The Pi returns only as an optional Stage 6 add-on for file access while the Wii is off and remote management.
6. **Every stage stands alone.** Each stage produces a tested, useful result with off-the-shelf parts before money goes into the next PCB (Section 7).

### Explicitly Excluded Subsystems (Simplifications Applied)

* **Pi Zero 2 W, dual-role USB switching, remote Power/Reset (Rev A):** Moved to the optional Stage 6 add-on (Section 7). The main board keeps an unpopulated expansion header (`J11`) for it. The earlier Pi + SPI + RP2350B Joybus design (revision 2.3 of this document, in git history) is the fallback if BlueRetro fails the Stage 2.0b gate.

* **M.2 SATA / `JMS578` / Dedicated 3.3V SSD Buck:** Removed. Eliminates 100Ω SATA III routing, a QFN-48 bridge IC, an external SPI Flash (`MX25L512`), a 30 MHz crystal, and an entire 3.3V/3A DC-DC rail.

* **4-Switch Buck-Boost (`TPS55288`):** Removed. Replaced by a single-chip 20V-to-12V Buck (`TPS54560BDDAR`), eliminating external Buck MOSFETs and Kelvin current-sense routing.

* **Four-port QSB status:** A 24-circuit FFC-2 pin map now assigns GPIO28–31 to Wii Mini ports 1–4. The `miniGCii` reference documents P1/P4 test pads and four GPIO lines beside the GPU, but P2/P3 pad coordinates have not been verified on the target motherboard. Do not fabricate or connect those two routes until board-specific identification and continuity checks are complete.

* **Analog Component/RGB Video:** Excluded; a miniRGBii-style component output is the fallback if the HDMI feasibility test (Stage 2.0a) fails.

* **Original Wi-Fi card:** Not on the AIO board; restoring it on the motherboard is network option W (item 4).

* **3.5mm Analog Audio:** Excluded from the final product only if HDMI audio is proven; until then an I2S DAC + 3.5 mm footprint remains as an unpopulated fallback.

## 2. Engineering Evaluations

### 2.1 Optical Drive (DVD) Removal

* Frees $\sim 130 \times 120 \times 25\ \text{mm}$ directly above the RF shield for the AIO PCB, internal USB flash drive, AX88772 adapter, and unobstructed laminar airflow.

* Cuts peak 12V rail draw from $\sim 30\ \text{W}$ to $\sim 24\ \text{W}$.

* `USB Loader GX` and `Nintendont` run 100% of Wii/GC libraries from the internal USB drive; the Wii Mini boots normally without the optical drive attached.

### 2.2 Mandatory Protection Circuits

1. **Back-to-Back PMOS Load Switch (`SI7115DN` x2):** Limits exposed `VBUS` capacitance to $\le 10\ \mu\text{F}$ per USB-IF PD 3.0.

2. **Hardware PD Under-Voltage Lockout (UVLO):** `STUSB4500` `POWER_OK2`/`POWER_OK3` open-drain pins OR-ed to the `EN` pin of the 12V Buck converter (`U2`). Prevents boot on weak 5V/12V chargers; requires a 15V or 20V PD contract.

3. **USB External Port eFuse (`TPS2553DBVR`):** Programmable current limit set to $1.5\ \text{A}$ ($R_{ILIM} = 33.2\ \text{k}\Omega$, 1%) on external USB-A port `J5` to prevent hot-plug brownouts.

4. **Standby-safe power sense (`WII_3V3_SENSE`):** Taken from a Wii rail that is **off in standby** (some rails stay up for WiiConnect24/LED); identify it in Stage 0. It enables the ESP32 regulator (`U27`), drives the hub's `VBUS_DET`, and is read by the `RP2350B` (GPIO36). It draws only input current from the Wii rail. (The Rev 2.3 USB-mux interlock is no longer needed: the Wii is the only USB host. Stage 6 must re-introduce an equivalent interlock on its add-on board.)

5. **Anti-Backpowering Level Shifter (`SN74AVC16T245`):** `Ioff` circuitry prevents 3.3V standby leakage into the unpowered 1.8V `AVE-RVL` chip.

6. **ESD & Surge Protection (IEC 61000-4-2):** `SMBJ22A` on `VBUS_RAW`, `TPD4E05U06` (0.45 pF) on HDMI TMDS, and `USBLC6-2SC6`/`USBLC6-4SC6` on USB-C CC, USB-A, microSD, and GC Ports 1–4 (Ports 2 & 3 pending pad verification).

7. **No back-powering of the console:** No AIO-side pull-up may connect a Wii signal to `3V3_LOG` or `5V1_SYS`. Joybus lines rely on the console's own pull-up. The ESP32 runs from `3V3_BT`, which `U27` enables only while `WII_3V3_SENSE` is high, so the ESP32 and the console power up and down together; an unpowered ESP32 presents only its input diodes to unpowered Wii lines. Verify during sequencing (Stage 5) that no current flows into the Joybus pins in either power order. The hub's self-powered 5 V never connects to the Wii's USB VBUS.

### 2.3 Cooling Upgrade (Noctua 5V PWM)

**Decision: Replace stock fan with a Noctua `NF-A4x10 5V PWM` (40×40×10 mm, 4-pin).**

* Feed **constant 5.1V** to Pin 2 and **GND** to Pin 1. Never chop the 5V rail with a low-side MOSFET.

* Drive **Pin 4 (PWM)** at 25 kHz via an open-drain `BSS138` from `RP2350B` GPIO28, and read **Pin 3 (TACH)** on GPIO29 with a $10\ \text{k}\Omega$ pull-up to 3.3V. The open-drain stage **inverts** the PWM (GPIO high = fan input pulled low = slower); the firmware must invert the duty cycle. With the GPIO released or the RP2350B not running, the fan's internal pull-up gives full speed, which is the intended fail-safe. The bounded fan curve in `software/pi-zero/src/wii_mini_unbound/thermal_policy.py` is the reference to port to C.

## 3. Mandatory 4-Layer PCB Stackup & Impedance Control

A **4-layer PCB** (1.6 mm FR-4, $T_g \ge 150^\circ\text{C}$, **ENIG finish**, JLCPCB `JLC04161H-7628`) is mandatory for 100Ω HDMI TMDS and 90Ω USB 2.0 High-Speed differential pairs.

| Layer | Type | Copper Weight | Thickness | Primary Function | 
| ----- | ----- | ----- | ----- | ----- | 
| **L1 (Top)** | Signal | 1.0 oz ($35\ \mu\text{m}$) | $0.035\ \text{mm}$ | All SMT ICs, HDMI TMDS, USB 2.0, Crystals, FFCs. | 
| *Prepreg* | *7628 (*$\varepsilon_r \approx 4.6$*)* | — | $0.2104\ \text{mm}$ | *Controlled dielectric for L1 microstrip impedance.* | 
| **L2 (Inner 1)** | **Solid GND** | 0.5 oz ($17.5\ \mu\text{m}$) | $0.0175\ \text{mm}$ | **Continuous, unbroken Ground Reference Plane.** Zero splits. | 
| *Core* | *FR-4* | — | $1.065\ \text{mm}$ | *Mechanical rigidity.* | 
| **L3 (Inner 2)** | Power / Low-Speed | 0.5 oz ($17.5\ \mu\text{m}$) | $0.0175\ \text{mm}$ | Segmented power pours (`VBUS_SW`, `12V_WII`, `5V1_SYS`, `3V3_LOG`) + I2C/SPI/GPIO. | 
| *Prepreg* | *7628 (*$\varepsilon_r \approx 4.6$*)* | — | $0.2104\ \text{mm}$ | *Symmetric dielectric.* | 
| **L4 (Bottom)** | Signal / Thermal | 1.0 oz ($35\ \mu\text{m}$) | $0.035\ \text{mm}$ | Decoupling caps, thermal copper pours with stitched vias, test points, 0Ω isolation jumpers. | 

### Controlled Impedance Geometry (`JLC04161H-7628`, L1 over L2 GND)

| Bus / Signal | Target Impedance | Trace Width ($W$) | Pair Spacing ($S$) | Max Intra-Pair Skew | Max Length | 
| ----- | ----- | ----- | ----- | ----- | ----- | 
| **HDMI TMDS** (`HSTX` $\to$ `J2`) | $100\ \Omega \pm 10\%$ diff | $0.18\ \text{mm}$ (7.1 mil) | $0.20\ \text{mm}$ (7.9 mil) | $< 0.15\ \text{mm}$ | $< 60\ \text{mm}$ | 
| **USB 2.0 HS** (All pairs) | $90\ \Omega \pm 10\%$ diff | $0.22\ \text{mm}$ (8.7 mil) | $0.18\ \text{mm}$ (7.1 mil) | $< 1.25\ \text{mm}$ | $< 100\ \text{mm}$ | 
| **microSD / AVE Bus** | $50\ \Omega \pm 10\%$ SE | $0.35\ \text{mm}$ (13.8 mil) | $\ge 3W$ clearance | $< 3\ \text{mm}$ (AVE) / $< 5\ \text{mm}$ (SD) | $< 80\ \text{mm}$ | 

## 4. Detailed KiCad Schematics (Section-by-Section)

### Sheet 1: Unified USB-C PD & Power Tree (`01_Power.kicad_sch`)

```
[J1: USB-C 16P]
  A4/B4/A9/B9 (VBUS) --+--> [D6: SMBJ22A] --> GND
                       +--> [C1: 4.7uF/50V 1206] --> GND  (Max 10uF per USB-IF)
                       +--> [U1: STUSB4500 Pin 22 (VBUS_VS_DISCH via 1k)]
                       +--> [Q1: SI7115DN S] === [Q1 D] --- [Q2 D] === [Q2 S] --> VBUS_SW
                                  |                                     |
                            Gate -+-----------------+- Gate             +--> [C2,C3: 22uF/35V] --> GND
                            [U1 Pin 19 VBUS_EN_SNK] +--- [R1: 100k] ---> VBUS_SW

  A5/B5 (CC1/CC2) --> [USBLC6-2SC6 ESD] --> [U1 Pin 4/5]
  U1 Pin 6/7 (SCL/SDA) --> SYS_I2C (RP2350B GPIO26/27, 4.7k pull-up to 3V3_LOG; status read only)
  U1 Pin 16/20 (POWER_OK2/3) --> [D7: BAT54C OR] --> PD_PWR_GOOD (Enables 12V Buck U2)
  U1 ALERT# (open-drain)    --> RP2350B GPIO30 (10k pull-up to 3V3_LOG)
  NVM: PDO1 5V/1.5A, PDO2 15V/3A, PDO3 20V/3A (never request more than a 3 A source offers)
       Program the NVM once on the bench (from the RP2350B over SYS_I2C, or through J11); the board must not depend on runtime I2C to negotiate.

```

**Unified DC-DC Regulation Rails (Fed from `VBUS_SW` = 20V or 15V):**

1. **12.0V / 5A Rail (`12V_WII`) — `U2: TPS54560BDDAR` (Single-Chip 60V/5A Buck, HSOIC-8):**

   * `VIN`: `VBUS_SW` ($2 \times 10\ \mu\text{F}/35\text{V}$ X7R + $100\ \text{nF}$). `EN`: `PD_PWR_GOOD` ($100\ \text{k}\Omega$ pull-down).

   * Switching freq: $500\ \text{kHz}$ ($R_T = 200\ \text{k}\Omega$). Inductor `L1`: $10\ \mu\text{H}$ ($I_{sat} \ge 7.5\ \text{A}$). Catch diode `D_SW1`: `B540C` (40V/5A Schottky).

   * Feedback: $R_{top} = 140\ \text{k}\Omega$ (1%), $R_{bot} = 10.0\ \text{k}\Omega$ (1%) $\to V_{out} = 12.0\ \text{V}$.

   * Output: $3 \times 22\ \mu\text{F}/25\text{V}$ X7R + $330\ \mu\text{F}/25\text{V}$ Polymer $\to$ `R_ISO1` (0Ω 1206) $\to$ `J_PWR_WII` (XT30, 18 AWG to Wii Mini DC-IN pads).

2. **5.1V / 5A Rail (`5V1_SYS`) — `U3: TPS54560BDDAR` (Identical IC to U2, HSOIC-8):**

   * `VIN`: `VBUS_SW`. `EN`: Floating (internal pull-up, active as soon as `VBUS_SW` is present).

   * Switching freq: $500\ \text{kHz}$ ($R_T = 200\ \text{k}\Omega$). Inductor `L2`: $6.8\ \mu\text{H}$ ($I_{sat} \ge 7.5\ \text{A}$). Catch diode `D_SW2`: `B540C`.

   * Feedback: $R_{top} = 53.6\ \text{k}\Omega$ (1%), $R_{bot} = 10.0\ \text{k}\Omega$ (1%) $\to V_{out} = 5.09\ \text{V}$.

   * Output: $4 \times 22\ \mu\text{F}/10\text{V}$ X7R + $470\ \mu\text{F}/10\text{V}$ Polymer $\to$ `R_ISO2` (0Ω 1206) $\to$ Noctua Fan Pin 2, `U5` LDO, `U27` ESP32 LDO, internal USB `J3`, network port `J9`, HDMI pin 18, expansion header `J11` (DNP), and `U6` (`TPS2553` eFuse for external USB `J5`).

3. **3.3V / 1.2A Logic Rail (`3V3_LOG`) — `U5: LDL1117S33R` (LDO, SOT-223):**

   * `VIN`: `5V1_SYS` ($10\ \mu\text{F}$ in/out) $\to$ `RP2350B`, `W25Q128`, `USB2514B`, `74AVC16T245` (`VCCB`), `TMP102`.

4. **3.3V / 0.6A Bluetooth Rail (`3V3_BT`) — `U27: AP2112K-3.3` (LDO with enable, SOT-23-5):**

   * `VIN`: `5V1_SYS`. `EN`: `WII_3V3_SENSE` via $10\ \text{k}\Omega$ series, $100\ \text{k}\Omega$ pull-down. Output $\ge 22\ \mu\text{F}$ + $100\ \mu\text{F}$ bulk near the module for ESP32 radio peaks ($\approx 0.5\ \text{A}$). Feeds only `MOD2` (ESP32). A separate rail keeps radio peaks off `3V3_LOG` and powers the ESP32 only while the Wii is on.

### Sheet 2: USB Hub, Internal Storage & Network Port (`02_USB_Storage.kicad_sch`)

The Wii is the only USB host. No muxes, interlock, or role switching on the Rev A board.

```
[Upstream]
  WII_USB_DP / WII_USB_DM (FFC-2 pins 2/3) ---> [U7: USB2514B Upstream USBDP_UP / USBDM_UP]

[Hub upstream VBUS detect]
  WII_3V3_SENSE --> [10k series] --> U7 VBUS_DET   (hub attaches only while the Wii is on)
  The hub's 5V1_SYS port power never connects to WII_USB_VBUS (no back-feed).

[Hub reset]
  U7 RESET_N <--- RP2350B GPIO31 (10k pull-up to 3V3_LOG, 100 nF RC so the hub also starts without firmware)

```

* `U7` (`USB2514B`): $24.000\ \text{MHz}$ crystal (`Y2`, $18\ \text{pF}$ caps), `RBIAS` = $12.0\ \text{k}\Omega$ (1%) to GND ($<3\ \text{mm}$). Default strap configuration (no EEPROM, no SMBus).

* **Port 1 (`DN1`):** Spare. Routed to the expansion header `J11` (DNP) for the optional Stage 6 add-on; fit $15\ \text{k}\Omega$ pull-downs otherwise. (Cost-down option: `USB2513B`, 3 ports, if Stage 6 is abandoned.)

* **Port 2 (`DN2`):** Routed directly (90Ω diff) to **`J3` (Internal USB-A Female Header)** fed by `5V1_SYS` ($100\ \mu\text{F}$ local bulk cap) for a low-profile 256GB/512GB USB flash drive.

* **Port 3 (`DN3`):** Routed through `USBLC6-2SC6` to **`J5` (External USB-A)** powered via `U6` (`TPS2553` 1.5A eFuse).

* **Port 4 (`DN4`):** Network port `J9`: internal USB-A or 4-pin header for a real AX88772-family USB-Ethernet adapter (the Wii's only supported network driver). An optional Wi-Fi client bridge connects on its Ethernet side.

* **Expansion header `J11` (DNP, 2×8, 2.54 mm):** `5V1_SYS`, `3V3_LOG`, GND ×3, `DN1` D+/D−, `SYS_I2C` SDA/SCL, `WII_3V3_SENSE`, `WII_PWR_BTN`, `WII_RST_BTN`, RP2350B GPIO32/33 (spare). Reserved for the optional Stage 6 Pi add-on; nothing on the Rev A board depends on it.

### Sheet 3: RP2350B Video Pipeline, HDMI HSTX & BlueRetro GameCube Ports (`03_RP2350_Video_GC.kicad_sch`)

```
[FFC-1 (26P) from QSB] (1.8V Domain)
  AVE_D0..D7, AVE_VCLK, AVE_CSYNC, I2S_BCLK, I2S_LRCLK, I2S_DATA
       |
       v
[U14: SN74AVC16T245DGGR] (VCCA = 1V8_AVE, VCCB = 3V3_LOG, DIR = 3V3_LOG, OE_N = GND)
       | (3.3V Domain)
       v
[U12: RP2350B (QFN-80)]
  GPIO0..7   <--- AVE_D0..D7_3V3
  GPIO8      <--- AVE_CSYNC_3V3
  GPIO9..11  <--- I2S_BCLK, I2S_LRCLK, I2S_DATA (3V3)
  GPIO20     <--- AVE_VCLK_3V3 (CLOCK_GPIN0 for Genlock)
  GPIO21     <--- AVE_AUX_3V3 (FFC-1 pin 21)
  GPIO36     <--- WII_3V3_SENSE (100k series; status and fan policy)
  
  GPIO12..19 (HSTX) ---> [8x 240R 1% 0402] ---> [U16A/B: TPD4E05U06] ---> [J2: Mini-HDMI]
  GPIO22     (HDMI_HPD) <--- [10k/20k Divider from J2 Pin 19]
  GPIO24     (DDC_SDA) <---> [BSS138 Level Shifter (3.3V <-> 5V)] <---> [J2 Pin 16 (SDA)]
  GPIO25     (DDC_SCL) <---> [BSS138 Level Shifter (3.3V <-> 5V)] <---> [J2 Pin 15 (SCL)]
  5V1_SYS --> [0.1A polyfuse + BAT54 reverse block] --> J2 Pin 18 (+5V to sink, >= 55 mA; required for EDID/source detect)
  J2 Pin 17 (DDC/CEC GND) --> GND
  
  GPIO26/27  <---> SYS_I2C SDA/SCL: STUSB4500 (0x28), TMP102 (0x48), Si5351A (0x60); 4.7k pull-ups to 3V3_LOG
  GPIO28     ---> Fan PWM (open-drain BSS138 Q10, inverted), 25 kHz
  GPIO29     <--- Fan TACH (10k pull-up to 3V3_LOG)
  GPIO30     <--- STUSB4500 ALERT#
  GPIO31     ---> USB2514B RESET_N
  GPIO32/33  <--> Spare, to expansion header J11
  SWDIO/SWCLK/RUN/GND/3V3 ---> [J10: SWD header, 2x5 1.27 mm or Tag-Connect]
  USB_DP/DM (RP2350B native USB) ---> [test pads for UF2 updates in BOOTSEL mode]

[MOD2: ESP32-WROOM-32UE (4 MB+ flash, U.FL antenna), BlueRetro firmware, powered from 3V3_BT]
  ESP32 GPIO (P1) <---> [100R Series] ---> ESD ---> FFC-2 pin 13 (GC_DATA_P1)
  ESP32 GPIO (P2) <---> [100R Series] ---> ESD ---> FFC-2 pin 21 (GC_DATA_P2)
  ESP32 GPIO (P3) <---> [100R Series] ---> ESD ---> FFC-2 pin 22 (GC_DATA_P3)
  ESP32 GPIO (P4) <---> [100R Series] ---> ESD ---> FFC-2 pin 14 (GC_DATA_P4)
    Exact ESP32 GPIOs: take them from the BlueRetro hardware documentation for the
    GameCube 4-port configuration; do not use ESP32 strapping pins. TBD until Stage 2.0b.
  No AIO-side pull-up: the console's own pull-up holds each line high. Optional DNP
  footprint: 10k to 3V3_WII (FFC-2 pin 19) only, for bench use without a console.
  FFC-2 pins 21/22 continue to motherboard Joybus lines P2/P3; exact GPU-adjacent pads remain to be identified and continuity-verified.
  Ports 2/3 have no protection parts on the motherboard: the QSB adds 100R series + ESD at each pad
  (all four ports, for symmetry). Rev A baseline is ports 1 and 4; ports 2/3 are enabled after measurement.
  EN/IO0/TXD0/RXD0/GND ---> [J13: UART programming header] + EN/BOOT tactile switches
  BlueRetro pairing button (SW_BT) and status LED per BlueRetro hardware docs
  U.FL ---> 2.4 GHz antenna mounted near a vent or on the case, away from the RF shield

[Audio fallback, DNP until HDMI audio passes Stage 2]
  I2S_BCLK/LRCLK/DATA (3V3) --> [PCM5102A DAC] --> [3.5 mm TRS J8]

```

* `DVDD` (1.1V Core): $3.3\ \mu\text{H}$ inductor ($I_{sat} \ge 800\ \text{mA}$) + $10\ \mu\text{F}$ X7R cap $< 2\ \text{mm}$ from `VREG_LX`/`VREG_VOUT`.

* Crystal `Y1`: $12.000\ \text{MHz}$ ($\pm 20\ \text{ppm}$), $1\ \text{k}\Omega$ series on `XOUT`, $2 \times 15\ \text{pF}$ load caps.

* QSPI Flash `U13`: `W25Q128JVSIQ` + `BOOTSEL` tactile switch ($1\ \text{k}\Omega$ to GND on `QSPI_SS`).

* Genlock Backup `U15`: `SI5351A-B-GT` footprint on `GPIO26`/`GPIO27` (`SYS_I2C`), `CLK0` via 0Ω option to `GPIO20`.

* **Pin budget:** Rev A uses about 31 RP2350B signals (video 22, HDMI control 3, housekeeping 6). An `RP2350A` (30 GPIO) does not fit without dropping a function, so the `RP2350B` stays; GPIO32–35 and 37–47 remain free.

### Sheet 4: microSD, Telemetry & Noctua Fan (`04_Control_Thermal.kicad_sch`)

* **Passive microSD (`J4: 104031-0811`):** Direct from `FFC-2` (`SD_CMD`, `SD_D0..D3`, `SD_CD` $\to$ `USBLC6-4SC6` $\to$ `J4`; `SD_CLK` via $33\ \Omega$ series).

* **Remote Power/Reset:** Not on the Rev A board. `WII_PWR_BTN` and `WII_RST_BTN` (FFC-2 pins 16/17) are routed only to the expansion header `J11` for the optional Stage 6 add-on.

* **Thermal Sensor (`U17: TMP102AIDRLR`):** On `SYS_I2C` (RP2350B GPIO26/27, Addr `0x48`; `STUSB4500` at `0x28`, `Si5351A` at `0x60`), placed near `U2`/`U3`.

* **Noctua 5V PWM Fan Header (`J_FAN`):** Pin 1 `GND`, Pin 2 `5V1_SYS`, Pin 3 `TACH` (RP2350B GPIO29 + $10\ \text{k}\Omega$ pull-up to `3V3_LOG`), Pin 4 `PWM` (open-drain `BSS138` driven by RP2350B GPIO28 at 25 kHz).

## 5. Wii Mini Schematic References & QSB Pinout

### 5.1 Community Reverse-Engineering References

Cross-check QSB coordinates against these verified community sources before ordering:

1. **BitBuilt Wii Mini Compendium** (`bitbuilt.net/forums/threads/wii-mini-documentation.6663/`): Layer-by-layer scans of `RVO-CPU-01` and `RVO-CPU-10`.

2. **Wii-Mini-Hacking GitHub** (`github.com/Wii-Mini-Hacking`): `Pimp-My-mini` guide, `miniRGBii` (`AVE-RVL` 0.5 mm pinout), and `miniGCii` (GC Port 1 & 4 test pad coordinates).

3. **webhdx `WiiMini-SDRST`**: Proven QSB layout for `RVO-CPU-01` microSD test points and Reset line.

4. **picoAVE / ElectronAVE**: Reference 1.8V digital YCbCr (`D0–D7`), `VCLK`, `CSYNC`, and `I2S` pinout on `AVE-RVL`.

*Critical Mechanical Note:* Verify whether your motherboard is `RVO-CPU-01` or `RVO-CPU-10`. Always print a 1:1 transparency overlay of the QSB Gerber and align it over your physical motherboard before fabrication. Desolder the original DC-IN barrel jack and solder the 18 AWG `12V_WII`/`GND` leads directly to its pads to preserve the factory input fuse.

### 5.2 Split QSB Architecture & Connector Pinout (`FFC-1` & `FFC-2`)

Because the Wii Mini tap points (`AVE-RVL`, microSD, USB, Joybus P1–P4, and Power/Reset) span separated regions of the motherboard with tall passives and heatsink clearances in between, the production tap interface is split into two local QSBs targeting `RVO-CPU-01` first (`RVO-CPU-10` deferred to separate QSB variants):

* **`QSB-Video` (`FFC-1`, 26-pin):** Local to `AVE-RVL` for 1.8V digital YCbCr and I2S.
* **`QSB-IO` (`FFC-2`, 24-pin):** Local to microSD, USB, Joybus, and control signals. Carries a 100 Ω series resistor and an ESD clamp at each Joybus pad (ports 2 and 3 have none on the motherboard). Keep `FFC-2` very short to preserve USB 2.0 High-Speed (90Ω differential) integrity; if cable length causes USB errors, route `WII_USB_DP`/`DM` over a dedicated short twisted pair instead of the FFC.

During Stage 1–2 prototyping, use short bench wires and off-the-shelf breakouts rather than fabricating QSBs prematurely.

**FFC-1 (26-Pin, 0.5 mm Pitch) — High-Speed Video & Audio Bus (1.8V Domain):**

* **GND (Coplanar Shielding):** Pins `1, 4, 7, 10, 13, 16, 19, 22, 26`

* **Clocks & Sync:** Pin `2` (`AVE_VCLK`), Pin `3` (`AVE_CSYNC`), Pin `21` (`AVE_AUX`)

* **YCbCr 8-bit Bus:** Pins `5, 6` (`D0, D1`), `8, 9` (`D2, D3`), `11, 12` (`D4, D5`), `14, 15` (`D6, D7`)

* **I2S Digital Audio:** Pin `17` (`I2S_BCLK`), Pin `18` (`I2S_LRCLK`), Pin `20` (`I2S_DATA`)

* **Reference Voltage:** Pins `23, 24` (`1V8_AVE` — feeds `U14` VCCA only, $<5\ \text{mA}$) | Pin `25` (`NC`)

**FFC-2 (24-Pin, 0.5 mm Pitch) — SD, USB, GC Ports 1–4, Control (3.3V Domain):**

* **GND:** Pins `1, 4, 11, 15, 20, 23, 24`

* **USB 2.0:** Pins `2, 3` (`WII_USB_DP`, `WII_USB_DM` from desoldered rear USB port pads)

* **Native microSD Test Points:** Pin `5` (`SD_CLK`), Pin `6` (`SD_CMD`), Pins `7–10` (`SD_D0–D3`), Pin `12` (`SD_CD`)

* **GameCube Joybus:** Pin `13` (`GC_DATA_P1`), Pin `21` (`GC_DATA_P2`), Pin `22` (`GC_DATA_P3`), and Pin `14` (`GC_DATA_P4`). Pins 21/22 are new; their motherboard endpoints are GPU-adjacent, not yet identified, and unprotected on the motherboard (optional ports; see Sheet 3).

* **Control & Sense:** Pin `16` (`WII_PWR_BTN`), Pin `17` (`WII_RST_BTN`) (Rev A: routed to `J11` only), Pin `18` (`WII_3V3_SENSE`), Pin `19` (`3V3_WII` for microSD VDD). The FFC-2 pinout is unchanged from revision 2.3, so the QSB does not depend on the controller decision.

## 6. Preliminary Bill of Materials (not order-ready)

| Designator | MPN | Package | Qty | Function | 
| ----- | ----- | ----- | ----- | ----- | 
| `U1` | `STUSB4500QTR` | QFN-24 | 1 | Autonomous USB-C PD sink controller, 60 W (20 V / 3 A) contract (I2C) | 
| `Q1, Q2` | `SI7115DN-T1-GE3` | PowerPAK 1212-8 | 2 | Back-to-back PMOS VBUS load switch | 
| `U2, U3` | `TPS54560BDDAR` | HSOIC-8 (PowerPAD) | 2 | **Unified** 60V/5A Buck: 12V (`U2`, ~2 A expected) & 5.1V (`U3`, ~3 A worst case) | 
| `U5` | `LDL1117S33R` | SOT-223 | 1 | Low-noise 3.3V/1.2A LDO for logic | 
| `U6` | `TPS2553DBVR` | SOT-23-6 | 1 | 1.5A eFuse for external USB-A (`J5`) | 
| `U7` | `USB2514B-AEZC` | SQFN-36 | 1 | 4-port USB 2.0 High-Speed Hub (`Y2`: 24 MHz) | 
| `U12` | `RP2350B` | QFN-80 (0.4 mm) | 1 | Dual-Core MCU: AVE capture, HSTX HDMI, fan/PD/hub housekeeping (`Y1`: 12 MHz) |
| `U13` | `W25Q128JVSIQ` | SOIC-8 | 1 | 16MB QSPI Flash for `RP2350B` | 
| `U14` | `SN74AVC16T245DGGR` | TSSOP-48 | 1 | 16-bit 1.8V-to-3.3V level shifter (`Ioff`) | 
| `U15` | `SI5351A-B-GT` | MSOP-10 | 1 | Optional I2C clock generator (Genlock backup) | 
| `U16A, B` | `TPD4E05U06DQAR` | USON-10 | 2 | 0.45 pF HDMI TMDS ESD protection | 
| `U17` | `TMP102AIDRLR` | SOT-563 | 1 | I2C temperature sensor | 
| `MOD2` | `ESP32-WROOM-32UE` (4 MB+ flash) | Module | 1 | BlueRetro firmware: Bluetooth controllers to four Joybus ports (original ESP32 required for Bluetooth Classic) |
| `ANT1` | TBD (2.4 GHz, U.FL) | Flex or stick antenna | 1 | ESP32 antenna, placed near a vent away from the RF shield |
| `U27` | `AP2112K-3.3TRG1` | SOT-23-5 | 1 | `3V3_BT` LDO for the ESP32, enabled by `WII_3V3_SENSE` |
| `J9` | TBD | USB-A or 4-pin header | 1 | Hub `DN4` network port for a real AX88772-family adapter |
| `J10` | TBD | 2×5 1.27 mm SWD | 1 | RP2350B SWD programming/debug |
| `J11` | TBD | 2×8 2.54 mm | 1 (DNP) | Expansion header for the optional Stage 6 Pi add-on |
| `J13` | TBD | 1×6 2.54 mm | 1 | ESP32 UART programming header |
| `FAN1` | `Noctua NF-A4x10 5V PWM` | 40×40×10 mm | 1 | Ultra-quiet 5V PWM active cooling | 
| `J1` | `USB4105-GF-A` | SMD 16-pin | 1 | 5A USB-C receptacle | 
| `J2` | `0474320001` | SMD 19-pin | 1 | Mini-HDMI Type C receptacle | 
| `J3, J5` | `67329-8000` | USB-A Female | 2 | Internal USB storage (`J3`) & External USB (`J5`) | 
| `J4` | `104031-0811` | SMD Push-Push | 1 | Right-angle microSD slot | 
| `J6, J7` | `0541042631` / TBD | FFC 0.5 mm ZIF | 2 | 26-pin FFC-1 and revised 24-circuit FFC-2 connector to QSB; confirm exact MPN, contact side, and flex compatibility |

## 7. Sequential Solo-Builder Execution Roadmap (Stages 0–5, optional Stage 6)

To minimize financial risk and avoid respinning a 4-layer PCBA due to unverified firmware or mechanical assumptions, follow this strict sequential workflow from easiest/zero-cost steps to final integration.

**Mapping to the project phases:** Stages 0 and 1 and Milestone 2.0b are carried out in **Phase 1** ([plan](phase1_existing_mods.md)) with existing mods. Milestones 2.0a and 2C are **Phase 2** milestones H0–H3 ([HDMI mod plan](../hardware/hdmi-mod/README.md)). Milestone 2B and Stages 3–6 are **Phase 3** and start only after Phase 2 H1 passes.

### Stage 0: Immediate Physical Recon (Zero Cost, No Soldering)

1. **Disassemble & Verify Board Revision:** Open the Wii Mini with a Tri-Wing screwdriver and confirm silkscreen revision (`RVO-CPU-01` vs. `RVO-CPU-10`).

2. **Photogrammetric Reference:** Take perpendicular top-down photos of both sides of the motherboard next to a millimeter ruler to aid QSB footprint verification.

3. **Mechanical Volume Check:** Temporarily remove the DVD optical drive to inspect available clearance for the AIO PCB, Noctua 40 mm fan, rear I/O cutouts (USB-C, Mini-HDMI, microSD), and measure the factory DVD screw boss coordinates for the planned 3D-printed internal mounting bracket (see [`hardware/mechanical/README.md`](../hardware/mechanical/README.md)).

### Stage 1: Softmod, 480p Enable, AX88772 Networking & FTP Proof (Easiest / Fastest Wins)

*No soldering required; prepares the console for 480p video testing and proves the network and file-transfer path with off-the-shelf parts.*

1. **Exploit & Backup:** Run **BlueBomb Micro** from a Linux PC or any Raspberry Pi with Bluetooth to install The Homebrew Channel and Priiloader. **Immediately dump a full NAND backup.**

2. **Anti-Brick Software Protocol (MANDATORY):**

   * Install `wiini-sd-patcher` and `Ethernet Enabler` (`AX88772` driver).

   * **CRITICAL:** Patch `IOS80` with **`nowifi`** **before** installing the full Wii System Menu 4.3. Installing a standard System Menu without `nowifi` on a Wi-Fi-less Wii Mini causes an immediate permanent brick.

   * Switch video output to **480p (EDTV/HDTV)** in System Settings.

3. **Validate Networking and Online Play (network gate, D4):** Connect a real AX88772-family USB-Ethernet adapter through a USB hub (as on the final board), run Ethernet Enabler, enable the Wiimmfi patch (Priiloader automatic disc patching or USB Loader GX), and play Mario Kart Wii online. Also try WiiLink services. Then add Wi-Fi with an off-the-shelf Ethernet-side client bridge (travel router in client/WISP mode). Record which adapter and silicon revision work.
   * **Online play works:** network option E is confirmed.
   * **It does not, or fully internal Wi-Fi is preferred:** choose option W and follow the community Wii Mini Wi-Fi restore guide (hardware + Wiini SD patcher + original System Menu 4.3). Respect its warnings: installing original Wii IOS without the card or patch bricks the console; keep the NAND backup and Priiloader/BootMii recovery ready.

4. **Validate File Transfer:** With a USB flash drive on the same hub, run a homebrew FTP server on the Wii (e.g., ftpii) and transfer a game over the AX88772 link. Confirm USB storage access, transfer speed, and that USB Loader GX / Nintendont load from the drive. If no FTP homebrew reaches the USB drive on the Wii Mini, file access falls back to removing the drive, or to the optional Stage 6 add-on.

### Stage 2: RP2350 Bench Proof-of-Concept (De-Risking Firmware First)

*Use an off-the-shelf `Raspberry Pi Pico 2` before spending money on a 4-layer PCB. Power the bench from USB or a current-limited lab supply; the console keeps its stock power adapter until Stage 5.*

* **Milestone 2.0a (HDMI feasibility on the real Wii Mini, first):** Verify a stable 480p color-bar pattern from a Pico 2 over HSTX (8 × 240 Ω to a Mini-HDMI breakout). Then tap the `AVE-RVL` digital bus of the real Wii Mini through a `74AVC16T245` breakout and show the console's image over HDMI, using picoAVE as a technical reference. **Pass:** continue with the HDMI plan. **Fail:** document why; the video plan falls back to component output (miniRGBii-style), which lowers the project's value and must be re-evaluated before any PCB spend.

* **Milestone 2.0b (BlueRetro gate: controller decision):** Wire an ESP32 dev board (`ESP32-WROOM-32`/`-32UE`) flashed with the BlueRetro release for GameCube to the Wii Mini's Port 1 and Port 4 test pads, powered from a bench 3.3 V supply switched by the Wii's standby-off rail. Add ports 2 and 3 only after their pads are identified and fitted with a series resistor and ESD clamp. Pass criteria:
  1. The console detects each port independently, in Wii and GameCube (Nintendont) software.
  2. Your controllers pair and reconnect reliably; the BlueRetro web configuration works.
  3. Input latency is acceptable (measure button-to-Joybus with a logic analyzer).
  4. Range is acceptable with the antenna inside the **closed** case, alongside the Wii's own Bluetooth radio.
  5. No current flows into the Joybus lines with the Wii off.

  Capture probe (`0x00`), origin (`0x41`), and poll (`0x40 03 00`) traces from BlueRetro and from a real GameCube controller; keep them in the repository as reference vectors. **Pass:** BlueRetro is the Rev A controller path. **Fail:** fall back to the project's RP2350B Joybus firmware (`firmware/rp2350`, already host-tested and PIO-simulated) with a controller source chosen at that point (the Pi bridge in `software/pi-zero`, or another BT host); restore the Rev 2.3 SPI routing.

* **Milestone 2B (Board housekeeping firmware):** On the Pico 2, implement fan PWM (inverted) + tachometer, `TMP102` reads, the fan curve with fail-safe full speed (port of `thermal_policy.py`), and `STUSB4500` status reads. Run it in the same image as the HSTX output.

* **Milestone 2C (Full AVE Capture, Audio & Genlock):** Extend the 2.0a capture to full quality with I2S audio. **Key decision resolved here:** Confirm whether `CLOCK_GPIN0` Genlock holds rock-solid HDMI sync or if populating the `Si5351A` clock generator is required.

* **Stage 2 exit gate:** HDMI feasibility passed (2.0a); BlueRetro passed 2.0b (or the fallback is chosen); HDMI audio works or the `PCM5102A` fallback is committed; housekeeping firmware runs alongside HSTX. Schematic capture (Stage 4) starts only after this gate, so the board carries only the chosen controller path.

### Stage 3: Split QSB Layout (`RVO-CPU-01`), 1:1 Fit Check & Low-Cost 2-Layer Fabrication

*Validate all mechanical tolerances against the Wii Mini before ordering the main 4-layer PCBA.*

1. **1:1 Paper/Transparency Check:** Route the 2-layer, 0.8 mm (or FPC flex) `QSB-Video` and `QSB-IO` boards in KiCad for `RVO-CPU-01`, print at 1:1 scale on paper or acetate, and verify alignment over every castellated pad (`AVE-RVL`, microSD, USB, GC Ports 1–4 once P2/P3 are located, Power/Reset).

2. **Fabricate & Solder QSBs:** Order only `QSB-Video` and `QSB-IO` (low cost), solder them flush to the motherboard, and verify continuity to `FFC-1` and `FFC-2`.

3. **Live Console Bench Test:** Using FFC-to-pin breakouts on the bench, verify passive microSD, GC Ports 1 and 4 (2 and 3 once protected and measured) with the Stage 2 BlueRetro bench setup, USB 2.0 integrity through the hub, and your Stage 2 Pico 2 HDMI pipeline on the live console.

### Stage 4: Main 4-Layer AIO PCB Layout & Turnkey PCBA Order

1. **Schematic Capture:** Capture Sheets 1–4 in KiCad following Section 4. Keep the main board revision-agnostic (interfacing only via `FFC-1` and `FFC-2`). If Stage 0 mechanical measurements show rear enclosure cutouts (USB-C, Mini-HDMI, external USB-A, microSD) do not align on the same plane as the main board, break those rear ports out to a small passive rear I/O daughterboard.

2. **4-Layer Layout:** Enforce the `JLC04161H-7628` stackup (unbroken L2 GND), 100Ω HDMI / 90Ω USB impedance, and include 0Ω rail isolation jumpers (`R_ISO1`/`R_ISO2` on 12V/5.1V plus isolation jumpers on `3V3_LOG` and subsystem branches) for safe staged bring-up.

3. **Factory SMT Assembly (PCBA):** Order turnkey assembly for all QFNs (`RP2350B`, `STUSB4500`, `USB2514B`, `TPS54560B`), the `ESP32-WROOM-32UE` module, and fine-pitch passives.

### Stage 5: Staged Bring-Up & Final Mechanical Integration

1. **Cold Check:** Inspect factory PCBA under magnification; verify zero shorts on all rails with `R_ISO1` and `R_ISO2` removed.

2. **Power Validation (board alone, no console connected):** First test with a current-limited supply and electronic or resistive dummy loads on `12V_WII` and `5V1_SYS`. Then connect a **60–65 W (20V / 3A) USB-C PD source** using a standard 3 A cable; also test a 45 W (15V / 3A) source. Verify `VBUS_SW = 20V`, `12V_WII = 12.0V`, `5V1_SYS = 5.1V`, and `3V3_LOG = 3.3V` ($< 50\ \text{mV}_{pp}$ ripple under load), then close `R_ISO1`/`R_ISO2`. Test the rails against the documented simultaneous-load budget; do not assume both converter maximum currents are available continuously. Before the first connection to the console, power the AIO board with the Wii side unpowered and verify that no current flows into the FFC-1/FFC-2 signal pins or the Wii 12 V input (Section 2.2, item 7).

3. **Firmware & USB Bring-Up:** Flash the validated Stage 2 firmware to the `RP2350B` (SWD header `J10`, or UF2 over the native USB pads in BOOTSEL mode) and the BlueRetro release to the ESP32 (`J13`). Verify that `3V3_BT` follows `WII_3V3_SENSE`, then verify the `USB2514B` hub with the internal drive (`J3`), the AX88772 adapter (`J9`), and the external port (`J5`) from the Wii.

4. **Final Enclosure Assembly:** Secure the AIO PCB (and optional rear I/O daughterboard) to the factory DVD drive standoffs using the planned PETG/ASA mounting bracket ([`hardware/mechanical/README.md`](../hardware/mechanical/README.md)); connect `FFC-1`, `FFC-2`, and the 18 AWG 12V power harness; mount the **Noctua NF-A4x10 5V PWM** and the ESP32 antenna; and verify the fan curve, controller range, and HDMI output with the case closed.

### Stage 6 (Optional): Pi Zero 2 W Add-On

*Only for builders who want file access while the Wii is off or remote management. Rev A works without it.*

* A small add-on board on the expansion header `J11` carrying a Pi Zero 2 W and its own USB mux, placed between `J3` and the internal drive, so the Pi can mount the drive while the Wii is off. It must re-introduce the Rev 2.3 safety logic on the add-on: a hardware interlock from `WII_3V3_SENSE`, clean unmount before any role change, and a solution for the physical power button pressed while the Pi owns the drive (hardware interface risk register, item 7).
* Optional functions: remote Power/Reset through `WII_PWR_BTN`/`WII_RST_BTN` on `J11`, telemetry over `SYS_I2C`, RP2350B flashing over SWD.
* The host-tested Pi software in `software/pi-zero` (fail-closed storage policy, board control, config validation) is the starting point. Adds ≈3 W; use a 60 W charger.

### Execution Priority Summary

| Stage | Focus | Cost / Risk | Key Milestone Unlocked | 
| ----- | ----- | ----- | ----- | 
| **Stage 0 (Immediate)** | Open Wii Mini, verify revision, take ruler photos | \$0 / None | Prevents designing for the wrong board revision | 
| **Stage 1 (Easiest)** | Console softmod + 480p + AX88772 online-play (Wiimmfi) test + Wii FTP to USB drive | Low / Very Low | Network path for online play chosen (E or W); file transfer verified |
| **Stage 2 (Critical)** | HDMI feasibility on the real Wii Mini $\to$ BlueRetro gate $\to$ housekeeping $\to$ full AVE capture/audio | Low / High Value | Proves the main novelty (HDMI) and the controller path before PCB spend |
| **Stage 3 (Mechanical)** | Design, 1:1 print check, and fab 2-layer QSB only | Low / Medium | Proves physical/electrical interface to Wii Mini | 
| **Stage 4 (Main PCB)** | KiCad 4-layer AIO PCB + turnkey factory PCBA | Medium-High / Controlled | Production-grade SMT hardware | 
| **Stage 5 (Final)** | Staged bring-up, fan firmware, enclosure assembly | Low / Controlled | Complete, reliable all-in-one console |
| **Stage 6 (Optional)** | Pi Zero 2 W add-on on `J11` | Medium / Optional | File access with the Wii off, remote management |
