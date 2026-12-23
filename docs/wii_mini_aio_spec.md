# Nintendo Wii Mini (RVO-CPU-01) All-in-One (AIO) Hardware Specification & KiCad Design Guide

> **Status: Work in Progress (WIP) — Design Baseline Only.**
> Do not fabricate or solder from this document yet. No motherboard pads, schematics, PCB layouts, or power budgets have been verified on real Wii Mini hardware. See [hardware_interface_risks.md](hardware_interface_risks.md) and [TODO.md](../TODO.md) for open validation gates.

**Document Revision:** 2.1 (Streamlined Solo-Builder Production Baseline + Sequential Roadmap)
**Target Platform:** Nintendo Wii Mini (`RVO-CPU-01` / `RVO-CPU-10` Motherboard)
**Target Manufacturing Standard:** IPC-2221B, IPC-2152, IPC-7351B/C, IPC-A-610 Class 2
**Assembly Strategy:** Turnkey SMT PCBA (JLCPCB / PCBWay) for all QFNs & passives; hand-solder Pi Zero 2 W, through-hole headers, and QSB.
**EDA Target:** KiCad 8 / KiCad 9

## 1. Executive Summary & System Scope

This document defines the complete, streamlined electrical, mechanical, thermal, and PCB layout specification for a custom **All-in-One (AIO) Modernization PCB** and companion **Quick Solder Board (QSB)** for the Nintendo Wii Mini. All high-risk/redundant complexity has been eliminated to produce a single-person-buildable, turnkey-PCBA-ready design.

### Included Subsystems (Streamlined Rev A Baseline)

1. **Unified USB-C Power Delivery (100W / 20V 5A design target):** Autonomous PD negotiation (`STUSB4500`) feeding **two identical single-chip buck converters** (`TPS54560BDDAR`: 12V/5A for the Wii Mini and 5.1V/5A for peripherals) plus a low-noise 3.3V LDO (`LDL1117S33R`). Use a 5A-rated electronically marked USB-C cable. The source rating is a design target, not proof that both output rails can sustain their maxima simultaneously; verify conversion losses, load budget, thermal limits, and transient margin.

2. **Digital Video & Audio (Mini-HDMI 480p):** `RP2350B` capturing 1.8V digital YCbCr + I2S from the `AVE-RVL` encoder and outputting native TMDS via the hardware `HSTX` peripheral.

3. **4x GameCube Controller Compatibility (Joybus):** `Raspberry Pi Zero 2 W` handles four Bluetooth Classic/BLE controllers (DualSense, Switch Pro, Xbox) and forwards low-latency state packets over SPI to four `RP2350B` PIO state machines. The intended hardware map assigns GPIO28–31 to Wii Mini ports 1–4 and expands FFC-2 from 20 to 24 circuits. Ports 1 and 4 have documented test pads; ports 2 and 3 require board-specific identification beside the GPU. The QSB routing is not yet verified or manufacturing-ready.

4. **Wi-Fi Networking (No Original Broadcom Module):** `Raspberry Pi Zero 2 W` operating in USB Gadget mode intended to emulate an `ASIX AX88772` USB-Ethernet adapter. Target-driver compatibility and the Wi-Fi forwarding mode (routing/NAT or a verified layer-2 bridge) are open Stage 1 validation items.

5. **Internal Low-Profile USB Storage & Dual-Role SFTP Switching:** 4-port High-Speed USB 2.0 Hub (`USB2514B`) with an internal USB-A port (for a high-speed low-profile 256GB/512GB USB flash drive, e.g., Samsung FIT Plus) + dual `TS3USB221` multiplexers allowing the Pi to mount the internal drive over Wi-Fi (Samba/SFTP) when the Wii is powered off.

6. **Native Passive microSD, Remote Control & Noctua Cooling:** Direct passthrough to the Wii Mini's native SD controller, opto-isolated Power/Reset control, SWD remote flashing, and active Noctua 5V PWM fan control.

### Explicitly Excluded Subsystems (Simplifications Applied)

* **M.2 SATA / `JMS578` / Dedicated 3.3V SSD Buck:** Removed. Eliminates 100Ω SATA III routing, a QFN-48 bridge IC, an external SPI Flash (`MX25L512`), a 30 MHz crystal, and an entire 3.3V/3A DC-DC rail.

* **4-Switch Buck-Boost (`TPS55288`):** Removed. Replaced by a single-chip 20V-to-12V Buck (`TPS54560BDDAR`), eliminating external Buck MOSFETs and Kelvin current-sense routing.

* **Four-port QSB status:** A 24-circuit FFC-2 pin map now assigns GPIO28–31 to Wii Mini ports 1–4. The `miniGCii` reference documents P1/P4 test pads and four GPIO lines beside the GPU, but P2/P3 pad coordinates have not been verified on the target motherboard. Do not fabricate or connect those two routes until board-specific identification and continuity checks are complete.

* **3.5mm Analog Audio, Original Wi-Fi SDIO Card, Analog Component/RGB Video:** Excluded.

## 2. Engineering Evaluations

### 2.1 Optical Drive (DVD) Removal

* Frees $\sim 130 \times 120 \times 25\ \text{mm}$ directly above the RF shield for the AIO PCB, Pi Zero 2 W, internal USB flash drive, and unobstructed laminar airflow.

* Cuts peak 12V rail draw from $\sim 30\ \text{W}$ to $\sim 24\ \text{W}$.

* `USB Loader GX` and `Nintendont` run 100% of Wii/GC libraries from the internal USB drive; the Wii Mini boots normally without the optical drive attached.

### 2.2 Mandatory Protection Circuits

1. **Back-to-Back PMOS Load Switch (`SI7115DN` x2):** Limits exposed `VBUS` capacitance to $\le 10\ \mu\text{F}$ per USB-IF PD 3.0.

2. **Hardware PD Under-Voltage Lockout (UVLO):** `STUSB4500` `POWER_OK2`/`POWER_OK3` open-drain pins OR-ed to the `EN` pin of the 12V Buck converter (`U2`). Prevents boot on weak 5V/12V chargers; requires a 15V or 20V PD contract.

3. **USB External Port eFuse (`TPS2553DBVR`):** Programmable current limit set to $1.5\ \text{A}$ ($R_{ILIM} = 33.2\ \text{k}\Omega$, 1%) on external USB-A port `J5` to prevent hot-plug brownouts.

4. **Hardware Interlock for USB Multiplexers:** `SN74LVC1G08` AND gate + `BSS138` inverter tied to `WII_3V3_SENSE` guarantees the Pi cannot switch `TS3USB221` into Host/SFTP mode while the Wii Mini is powered on.

5. **Anti-Backpowering Level Shifter (`SN74AVC16T245`):** `Ioff` circuitry prevents 3.3V standby leakage into the unpowered 1.8V `AVE-RVL` chip.

6. **ESD & Surge Protection (IEC 61000-4-2):** `SMBJ22A` on `VBUS_RAW`, `TPD4E05U06` (0.45 pF) on HDMI TMDS, and `USBLC6-2SC6`/`USBLC6-4SC6` on USB-C CC, USB-A, microSD, and GC Ports 1–4 (Ports 2 & 3 pending pad verification).

### 2.3 Cooling Upgrade (Noctua 5V PWM)

**Decision: Replace stock fan with a Noctua `NF-A4x10 5V PWM` (40×40×10 mm, 4-pin).**

* Feed **constant 5.1V** to Pin 2 and **GND** to Pin 1. Never chop the 5V rail with a low-side MOSFET.

* Drive **Pin 4 (PWM)** at 25 kHz via an open-drain `BSS138` from `PI_GPIO18`, and read **Pin 3 (TACH)** on `PI_GPIO23` with a $10\ \text{k}\Omega$ pull-up to 3.3V.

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
  U1 Pin 6/7 (SCL/SDA) --> PI_I2C1_SCL/SDA (4.7k pull-up to 3V3_LOG)
  U1 Pin 16/20 (POWER_OK2/3) --> [D7: BAT54C OR] --> PD_PWR_GOOD (Enables 12V Buck U2)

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

   * Output: $4 \times 22\ \mu\text{F}/10\text{V}$ X7R + $470\ \mu\text{F}/10\text{V}$ Polymer $\to$ `R_ISO2` (0Ω 1206) $\to$ Pi Zero 2 W, Noctua Fan Pin 2, `U5` LDO, internal USB `J3`, and `U6` (`TPS2553` eFuse for external USB `J5`).

3. **3.3V / 1.2A Logic Rail (`3V3_LOG`) — `U5: LDL1117S33R` (LDO, SOT-223):**

   * `VIN`: `5V1_SYS` ($10\ \mu\text{F}$ in/out) $\to$ `RP2350B`, `W25Q128`, `USB2514B`, `74AVC16T245` (`VCCB`).

### Sheet 2: Dual-Role USB Hub, Pi Zero 2 W & Internal USB Storage (`02_USB_Storage.kicad_sch`)

```
[Hardware Interlock]
  WII_3V3_SENSE ---> [Inverter Q6: BSS138] ---> WII_OFF_N (HIGH when Wii is OFF)
  WII_OFF_N & PI_USB_MODE_REQ ---> [U19: SN74LVC1G08 AND] ---> USB_MUX_SEL

[U8: TS3USB221 (MUX 1)]
  D1+/D1- (SEL=0) <--- WII_USB_DP / WII_USB_DM (from FFC-2)
  D2+/D2- (SEL=1) <--- PI_OTG_DP / PI_OTG_DM   (from Pi Zero 2 W)
  D+/D-   (COM)   ---> [U7: USB2514B Upstream USBDM_UP / USBDP_UP]

[U9: TS3USB221 (MUX 2)]
  D1+/D1- (SEL=0) <--- [U7: USB2514B Port 1 USBDM_DN1 / USBDP_DN1]
  D2+/D2- (SEL=1) <--- Floating (No Connect)
  OE_N            <--- USB_MUX_SEL (Disables Port 1 path when Pi is Upstream)
  D+/D-   (COM)   ---> PI_OTG_DP / PI_OTG_DM

[Pi Zero 2 W OTG_ID Control]
  USB_MUX_SEL ---> [Q7: BSS138 Gate] (Drains PI_OTG_ID to GND when SEL=1 -> Host Mode)

```

* `U7` (`USB2514B`): $24.000\ \text{MHz}$ crystal (`Y2`, $18\ \text{pF}$ caps), `RBIAS` = $12.0\ \text{k}\Omega$ (1%) to GND ($<3\ \text{mm}$), `RESET_N` driven by `PI_GPIO27`.

* **Port 2 (`DN2`):** Routed directly (90Ω diff) to **`J3` (Internal USB-A Female Header)** fed by `5V1_SYS` ($100\ \mu\text{F}$ local bulk cap) for a low-profile 256GB/512GB USB flash drive.

* **Port 3 (`DN3`):** Routed through `USBLC6-2SC6` to **`J5` (External USB-A)** powered via `U6` (`TPS2553` 1.5A eFuse).

* **Port 4 (`DN4`):** Unpopulated test pads with $15\ \text{k}\Omega$ pull-downs.

### Sheet 3: RP2350B Video Pipeline, HDMI HSTX & Current GameCube Routes (`03_RP2350_Video_GC.kicad_sch`)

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
  
  GPIO12..19 (HSTX) ---> [8x 240R 1% 0402] ---> [U16A/B: TPD4E05U06] ---> [J2: Mini-HDMI]
  GPIO22     (HDMI_HPD) <--- [10k/20k Divider from J2 Pin 19]
  GPIO24/25  (DDC_SDA/SCL) <---> [2x BSS138 Level Shifters (3.3V <-> 5V)] <---> [J2 Pin 15/16]
  
  GPIO28 (GC_DATA_P1) <---> [100R Series] <---> [1k Pull-up to 3V3_LOG] ---> ESD ---> FFC-2 pin 13
  GPIO29 (GC_DATA_P2) <---> [100R Series] <---> [1k Pull-up to 3V3_LOG] ---> ESD ---> FFC-2 pin 21
  GPIO30 (GC_DATA_P3) <---> [100R Series] <---> [1k Pull-up to 3V3_LOG] ---> ESD ---> FFC-2 pin 22
  GPIO31 (GC_DATA_P4) <---> [100R Series] <---> [1k Pull-up to 3V3_LOG] ---> ESD ---> FFC-2 pin 14
  FFC-2 pins 21/22 continue to motherboard Joybus lines P2/P3; exact GPU-adjacent pads remain to be identified and continuity-verified.

  GPIO32..35 (SPI0) <---> Pi Zero 2 W SPI0 (MISO/CS/SCK/MOSI for BT Controllers)
  SWCLK/SWDIO/RUN   <---> [3x 33R Series] <---> Pi Zero 2 W GPIOs (OpenOCD Remote Flash)

```

* `DVDD` (1.1V Core): $3.3\ \mu\text{H}$ inductor ($I_{sat} \ge 800\ \text{mA}$) + $10\ \mu\text{F}$ X7R cap $< 2\ \text{mm}$ from `VREG_LX`/`VREG_VOUT`.

* Crystal `Y1`: $12.000\ \text{MHz}$ ($\pm 20\ \text{ppm}$), $1\ \text{k}\Omega$ series on `XOUT`, $2 \times 15\ \text{pF}$ load caps.

* QSPI Flash `U13`: `W25Q128JVSIQ` + `BOOTSEL` tactile switch ($1\ \text{k}\Omega$ to GND on `QSPI_SS`).

* Genlock Backup `U15`: `SI5351A-B-GT` footprint on `GPIO26`/`GPIO27` (`SYS_I2C`), `CLK0` via 0Ω option to `GPIO20`.

### Sheet 4: microSD, Remote Control, Telemetry & Noctua Fan (`04_Control_Thermal.kicad_sch`)

* **Passive microSD (`J4: 104031-0811`):** Direct from `FFC-2` (`SD_CMD`, `SD_D0..D3`, `SD_CD` $\to$ `USBLC6-4SC6` $\to$ `J4`; `SD_CLK` via $33\ \Omega$ series).

* **Remote Power/Reset (`U18: TLP291-4`):** Ch1 (`PI_GPIO5` $\to$ $330\ \Omega$) across `WII_PWR_BTN`/`GND`; Ch2 (`PI_GPIO6` $\to$ $330\ \Omega$) across `WII_RST_BTN`/`GND`.

* **Thermal Sensor (`U17: TMP102AIDRLR`):** On `PI_I2C1` (Addr `0x48`), placed near `U2`/`U3`.

* **Noctua 5V PWM Fan Header (`J_FAN`):** Pin 1 `GND`, Pin 2 `5V1_SYS`, Pin 3 `TACH` (`PI_GPIO23` + $10\ \text{k}\Omega$ pull-up to `3V3_LOG`), Pin 4 `PWM` (open-drain `BSS138` driven by `PI_GPIO18` at 25 kHz).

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
* **`QSB-IO` (`FFC-2`, 24-pin):** Local to microSD, USB, Joybus, and control signals. Keep `FFC-2` very short to preserve USB 2.0 High-Speed (90Ω differential) integrity; if cable length causes USB errors, route `WII_USB_DP`/`DM` over a dedicated short twisted pair instead of the FFC.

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

* **GameCube Joybus:** Pin `13` (`GC_DATA_P1`), Pin `21` (`GC_DATA_P2`), Pin `22` (`GC_DATA_P3`), and Pin `14` (`GC_DATA_P4`). Pins 21/22 are new; their motherboard endpoints are GPU-adjacent and not yet identified.

* **Control & Sense:** Pin `16` (`WII_PWR_BTN`), Pin `17` (`WII_RST_BTN`), Pin `18` (`WII_3V3_SENSE`), Pin `19` (`3V3_WII` for microSD VDD)

## 6. Preliminary Bill of Materials (not order-ready)

| Designator | MPN | Package | Qty | Function | 
| ----- | ----- | ----- | ----- | ----- | 
| `U1` | `STUSB4500QTR` | QFN-24 | 1 | Autonomous USB-C PD 100W controller (I2C) | 
| `Q1, Q2` | `SI7115DN-T1-GE3` | PowerPAK 1212-8 | 2 | Back-to-back PMOS VBUS load switch | 
| `U2, U3` | `TPS54560BDDAR` | HSOIC-8 (PowerPAD) | 2 | **Unified** 60V/5A Buck: 12V/5A (`U2`) & 5.1V/5A (`U3`) | 
| `U5` | `LDL1117S33R` | SOT-223 | 1 | Low-noise 3.3V/1.2A LDO for logic | 
| `U6` | `TPS2553DBVR` | SOT-23-6 | 1 | 1.5A eFuse for external USB-A (`J5`) | 
| `U7` | `USB2514B-AEZC` | SQFN-36 | 1 | 4-port USB 2.0 High-Speed Hub (`Y2`: 24 MHz) | 
| `U8, U9` | `TS3USB221RSER` | UQFN-10 | 2 | Dual-Role USB 2.0 switches (Console / SFTP) | 
| `U12` | `RP2350B` | QFN-80 (0.4 mm) | 1 | Dual-Core MCU: HSTX HDMI + four planned Joybus targets; QSB routing not yet verified (`Y1`: 12 MHz) |
| `U13` | `W25Q128JVSIQ` | SOIC-8 | 1 | 16MB QSPI Flash for `RP2350B` | 
| `U14` | `SN74AVC16T245DGGR` | TSSOP-48 | 1 | 16-bit 1.8V-to-3.3V level shifter (`Ioff`) | 
| `U15` | `SI5351A-B-GT` | MSOP-10 | 1 | Optional I2C clock generator (Genlock backup) | 
| `U16A, B` | `TPD4E05U06DQAR` | USON-10 | 2 | 0.45 pF HDMI TMDS ESD protection | 
| `U17` | `TMP102AIDRLR` | SOT-563 | 1 | I2C temperature sensor | 
| `U18` | `TLP291-4(GB,E)` | SO-16 | 1 | Optocoupler for remote Power & Reset | 
| `U19` | `SN74LVC1G08DBVR` | SOT-23-5 | 1 | Hardware interlock AND gate for USB muxes | 
| `MOD1` | `Raspberry Pi Zero 2 W` | Module | 1 | Wi-Fi (`AX88772`), BT controllers, SFTP, OpenOCD SWD | 
| `FAN1` | `Noctua NF-A4x10 5V PWM` | 40×40×10 mm | 1 | Ultra-quiet 5V PWM active cooling | 
| `J1` | `USB4105-GF-A` | SMD 16-pin | 1 | 5A USB-C receptacle | 
| `J2` | `0474320001` | SMD 19-pin | 1 | Mini-HDMI Type C receptacle | 
| `J3, J5` | `67329-8000` | USB-A Female | 2 | Internal USB storage (`J3`) & External USB (`J5`) | 
| `J4` | `104031-0811` | SMD Push-Push | 1 | Right-angle microSD slot | 
| `J6, J7` | `0541042631` / TBD | FFC 0.5 mm ZIF | 2 | 26-pin FFC-1 and revised 24-circuit FFC-2 connector to QSB; confirm exact MPN, contact side, and flex compatibility |

## 7. Sequential Solo-Builder Execution Roadmap (Stages 0–5)

To minimize financial risk and avoid respinning a 4-layer PCBA due to unverified firmware or mechanical assumptions, follow this strict sequential workflow from easiest/zero-cost steps to final integration.

### Stage 0: Immediate Physical Recon (Zero Cost, No Soldering)

1. **Disassemble & Verify Board Revision:** Open the Wii Mini with a Tri-Wing screwdriver and confirm silkscreen revision (`RVO-CPU-01` vs. `RVO-CPU-10`).

2. **Photogrammetric Reference:** Take perpendicular top-down photos of both sides of the motherboard next to a millimeter ruler to aid QSB footprint verification.

3. **Mechanical Volume Check:** Temporarily remove the DVD optical drive to inspect available clearance for the AIO PCB, Noctua 40 mm fan, rear I/O cutouts (USB-C, Mini-HDMI, microSD), and measure the factory DVD screw boss coordinates for the planned 3D-printed internal mounting bracket (see [`hardware/mechanical/README.md`](../hardware/mechanical/README.md)).

### Stage 1: Softmod, 480p Enable & Pi Zero 2 W Wi-Fi Networking Proof (Easiest / Fastest Wins)

*No soldering required; prepares the console for 480p video testing and validates the Linux networking stack.*

1. **Exploit & Backup:** Run **BlueBomb Micro** directly from the `Raspberry Pi Zero 2 W` to install The Homebrew Channel and Priiloader. **Immediately dump a full NAND backup.**

2. **Anti-Brick Software Protocol (MANDATORY):**

   * Install `wiini-sd-patcher` and `Ethernet Enabler` (`AX88772` driver).

   * **CRITICAL:** Patch `IOS80` with **`nowifi`** **before** installing the full Wii System Menu 4.3. Installing a standard System Menu without `nowifi` on a Wi-Fi-less Wii Mini causes an immediate permanent brick.

   * Switch video output to **480p (EDTV/HDTV)** in System Settings.

3. **Validate Wi-Fi Networking:** Configure a Pi USB Ethernet gadget and verify the Wii Mini's driver recognizes it and transfers data. Do not treat generic CDC-ECM/RNDIS enumeration as AX88772 compatibility. Start with routed/NAT forwarding to Wi-Fi; use a transparent bridge only after verifying the Pi Wi-Fi client and access point support it.

4. **Validate Read-Only OS & SFTP:** Configure Linux rootfs in read-only mode (`overlayfs`) and test mounting a USB flash drive via a standard hub to transfer games over Samba/SFTP.

### Stage 2: RP2350 Bench Proof-of-Concept (De-Risking Firmware First)

*Use an off-the-shelf `Raspberry Pi Pico 2` before spending money on a 4-layer PCB.*

* **Milestone 2A (HSTX HDMI Output):** Wire a Pico 2 to a Mini-HDMI breakout via $8 \times 240\ \Omega$ series resistors and verify a stable 480p color-bar test pattern on your TV.

* **Milestone 2B (Bluetooth** $\to$ **SPI** $\to$ **Joybus):** Implement the Pi Zero 2 W Bluetooth controller daemon for four pads, send four state slots over SPI to the Pico 2, then verify all four independent 250 kbps Joybus outputs on a logic analyzer. The planned map is GPIO28–31 via FFC-2 pins 13, 21, 22, and 14 for ports 1–4. Identify and continuity-test the two GPU-adjacent Port 2/3 lines on the target motherboard before integration; see [the QSB four-port map](../hardware/qsb/joybus-four-port-map.csv).

* **Milestone 2C (AVE Video Capture & Genlock):** Connect a `74AVC16T245` breakout (1.8V $\to$ 3.3V) to capture digital YCbCr + I2S from `AVE-RVL`. **Key decision resolved here:** Confirm whether `CLOCK_GPIN0` Genlock holds rock-solid HDMI sync or if populating the `Si5351A` clock generator is required.

### Stage 3: Split QSB Layout (`RVO-CPU-01`), 1:1 Fit Check & Low-Cost 2-Layer Fabrication

*Validate all mechanical tolerances against the Wii Mini before ordering the main 4-layer PCBA.*

1. **1:1 Paper/Transparency Check:** Route the 2-layer, 0.8 mm (or FPC flex) `QSB-Video` and `QSB-IO` boards in KiCad for `RVO-CPU-01`, print at 1:1 scale on paper or acetate, and verify alignment over every castellated pad (`AVE-RVL`, microSD, USB, GC Ports 1–4 once P2/P3 are located, Power/Reset).

2. **Fabricate & Solder QSBs:** Order only `QSB-Video` and `QSB-IO` (low cost), solder them flush to the motherboard, and verify continuity to `FFC-1` and `FFC-2`.

3. **Live Console Bench Test:** Using FFC-to-pin breakouts on the bench, verify passive microSD, Reset button, GC Ports 1 & 4 (plus P2/P3 once verified by continuity), USB 2.0 integrity, and your Stage 2 Pico 2 HDMI pipeline on the live console.

### Stage 4: Main 4-Layer AIO PCB Layout & Turnkey PCBA Order

1. **Schematic Capture:** Capture Sheets 1–4 in KiCad following Section 4. Keep the main board revision-agnostic (interfacing only via `FFC-1` and `FFC-2`). If Stage 0 mechanical measurements show rear enclosure cutouts (USB-C, Mini-HDMI, external USB-A, microSD) do not align on the same plane as the main board, break those rear ports out to a small passive rear I/O daughterboard.

2. **4-Layer Layout:** Enforce the `JLC04161H-7628` stackup (unbroken L2 GND), 100Ω HDMI / 90Ω USB impedance, and include 0Ω rail isolation jumpers (`R_ISO1`/`R_ISO2` on 12V/5.1V plus isolation jumpers on `3V3_LOG` and subsystem branches) for safe staged bring-up.

3. **Factory SMT Assembly (PCBA):** Order turnkey assembly for all QFNs (`RP2350B`, `STUSB4500`, `USB2514B`, `TS3USB221`, `TPS54560B`) and fine-pitch passives.

### Stage 5: Staged Bring-Up & Final Mechanical Integration

1. **Cold Check:** Inspect factory PCBA under magnification; verify zero shorts on all rails with `R_ISO1` and `R_ISO2` removed.

2. **Power Validation:** Connect a **100W (20V / 5A) USB-C PD source** using a 5A-rated electronically marked cable. Verify `VBUS_SW = 20V`, `12V_WII = 12.0V`, `5V1_SYS = 5.1V`, and `3V3_LOG = 3.3V` ($< 50\ \text{mV}_{pp}$ ripple under load), then close `R_ISO1`/`R_ISO2`. Test the rails against the documented simultaneous-load budget; do not assume both converter maximum currents are available continuously.

3. **USB & SWD Bring-Up:** Verify `USB2514B` + internal USB drive (`J3`) in Console Mode (`SEL=0`) and Pi Host Mode (`SEL=1`). Flash the validated Stage 2 firmware to `RP2350B` from the Pi Zero 2 W via SWD/OpenOCD.

4. **Final Enclosure Assembly:** Secure the AIO PCB (and optional rear I/O daughterboard) to the factory DVD drive standoffs using the planned PETG/ASA mounting bracket ([`hardware/mechanical/README.md`](../hardware/mechanical/README.md)); connect `FFC-1`, `FFC-2`, and the 18 AWG 12V power harness; mount the **Noctua NF-A4x10 5V PWM**; and finalize the Pi Python/systemd daemon (TMP102 thermal fan curve, automatic SFTP switching via `WII_3V3_SENSE`, and remote Power/Reset).

### Execution Priority Summary

| Stage | Focus | Cost / Risk | Key Milestone Unlocked | 
| ----- | ----- | ----- | ----- | 
| **Stage 0 (Immediate)** | Open Wii Mini, verify revision, take ruler photos | \$0 / None | Prevents designing for the wrong board revision | 
| **Stage 1 (Easiest)** | Pi Zero 2 W: console setup + 480p + USB gadget/Wi-Fi compatibility proof | Low / Very Low | Softmodded 480p console with verified network connectivity |
| **Stage 2 (Critical)** | Pico 2 bench: HSTX HDMI $\to$ Joybus SPI $\to$ AVE capture | Low / High Value | De-risks custom firmware before PCB spend | 
| **Stage 3 (Mechanical)** | Design, 1:1 print check, and fab 2-layer QSB only | Low / Medium | Proves physical/electrical interface to Wii Mini | 
| **Stage 4 (Main PCB)** | KiCad 4-layer AIO PCB + turnkey factory PCBA | Medium-High / Controlled | Production-grade SMT hardware | 
| **Stage 5 (Final)** | Staged bring-up, Noctua PWM daemon, enclosure assembly | Low / Controlled | Complete, reliable all-in-one console | 
