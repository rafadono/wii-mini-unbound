# Design Audit and Reference Diagrams (2026-12)

Status: review of the repository as of commit `48d64bf`. Nothing here was measured on hardware. Findings are based on reading the specification, the firmware/software sources, and public protocol documentation; items marked *verify* need a datasheet or bench check before they are acted on.

Host tests at the audited commit: 50 Python tests pass and the portable C test passes. Several of the firmware findings below are **not caught by those tests because the tests encode the same assumption as the code**.

> **Architecture change (2026-12-24, spec revision 3.0):** Rev A drops the Pi Zero 2 W. BlueRetro on an `ESP32-WROOM-32UE` drives the four Joybus lines, the RP2350B handles video and housekeeping only, and the Pi becomes an optional Stage 6 add-on. The living diagrams and pin maps are now in [architecture.md](architecture.md). Findings F1–F4, F8, F10–F12, and F14 concern the Pi/SPI/RP2350B-Joybus path, which remains in the repository as the fallback if BlueRetro fails the Stage 2.0b gate.

## 0. Resolution status (2026-12-23)

All findings below were addressed in the repository the same day. "Fixed" means changed in code or specification and checked on the host. None of it is verified on hardware yet.

| # | Status | Where |
| --- | --- | --- |
| F1 | Fixed | `joybus.pio` rewritten: 8-bit autopush, end of command detected by ~4 µs idle (marker `0xFFFFFFFF`), ISR cleared at every command start |
| F2 | Fixed | `joybus_wire.c`: N × 8 bits + one stop bit; `WII_JOYBUS_TX_WORD_COUNT` = 3 |
| F3 | Fixed | `joybus_report.c`: libogc layout; tests use independent vectors |
| F4 | Fixed | SPI mode 3 in firmware and `controller_bridge.py`; single DMA re-armed on every CS rising edge |
| F5 | Fixed | Spec Sheet 3 has no AIO pull-ups; firmware disables pulls, sets 12 mA drive, and ignores commands while `WII_POWER_SENSE_PIN` (GPIO36) is low |
| F6 | Fixed | Spec Sheet 3: pin 18 +5 V via polyfuse + BAT54; DDC SDA → pin 16, SCL → pin 15 |
| F7 | Fixed (scope) | Spec: HDMI audio is a Stage 2 gate; DNP `PCM5102A` + 3.5 mm fallback added; TODO entry |
| F8 | Fixed | Spec Sheet 2: `VBUS_DET` selected by `U20` from `USB_MUX_SEL`; no back-feed to Wii VBUS |
| F9 | Fixed | 60 W (20 V / 3 A) contract with 15 V / 3 A fallback across spec, README, and risk register |
| F10 | Fixed (design) | Standby-off sense rail required; `U21` disconnects the physical power button while the Pi owns the drive |
| F11 | Documented | Risk register #13; must be prototyped in Stage 1 |
| F12 | Fixed | Pin maps in spec Sheets 1–4 (Pi BCM 4/16/17/22/24/25/26, RP2350B GPIO21/36) |
| F13 | Fixed | Baseline is now a real AX88772 on hub `DN4` + optional Wi-Fi bridge; Pi gadget is a research track |
| F14 | Fixed | Bench SPI moved to Pico 2 GPIO0–3 |
| F15 | Fixed | Origin/recalibrate replies are centred; probe status byte still needs a real-controller capture (TODO) |
| F16 | Fixed | Spec header aligned; BOM gains the missing protection, magnetics, crystal, and new parts |
| F17 | Fixed | Inversion documented in spec §2.3 and Pi design |
| F18 | Fixed | **New:** the original `joybus.pio` did not assemble (`[31]` delays exceed the 3-bit delay field left by `.side_set 1 opt`). The new program runs at 8 MHz with a mandatory side-set and is assembled and simulated in CI (`tests/sim_joybus_pio.py`) |

## 1. Findings

Severity: **Critical** = the feature cannot work as written; **High** = likely failure or hardware damage risk; **Medium** = design gap or inconsistency; **Low** = cleanup.

| # | Sev. | Area | Finding | Suggested fix |
| --- | --- | --- | --- | --- |
| F1 | Critical | Firmware, Joybus RX (`joybus.pio`, `joybus_emulator.c`) | The PIO autopushes every **9** bits and the CPU treats bit 0 of each push as an end-of-command flag. Joybus has no per-byte framing bit: a command is N×8 data bits followed by a single stop bit. A 1-byte command (`0x00`, `0x41`) happens to decode correctly, but the 25-bit poll `0x40 0x03 0x00` decodes as `0x40`, `0x06`, and 7 bits remain stuck in the ISR, so **the poll command is never answered** and every later command is misaligned. | Push 8 bits per byte and detect the end of the command by line idle (no falling edge within ~5 µs after a sampled `1`), or count expected bits per command. Add a resync on idle. |
| F2 | Critical | Firmware, Joybus TX (`joybus_wire.c`) | `wii_joybus_pack_response` inserts a 9th bit after every byte (`0` between bytes, `1` after the last). On the wire this adds extra `0` bits inside the response (probe reply = 27 bits instead of 24 + stop), so the console receives corrupted data. | Pack N×8 data bits followed by one stop bit. Update the test to assert that layout. |
| F3 | Critical | Firmware, report (`joybus_report.c`) | Button bits are mirrored. The GameCube poll report is, MSB first: byte 0 = `0 0 [origin] Start Y X B A`, byte 1 = `1 L R Z Up Down Right Left` (matches libogc `PAD_BUTTON_*`). The code places A at bit 7 and the constant `1` at bit 0 of byte 1. The test asserts the mirrored values (`0xA0`, `0x81`, origin `0xA4`). | Reverse both bytes; origin flag at bit 5 of byte 0; constant `1` at bit 7 of byte 1. Fix the test vectors. |
| F4 | High | Firmware, SPI (`joybus_emulator.c`, `controller_link_probe.c`) and bridge | SPI **mode 0** with the RP2350 (PL022) as slave: with CPHA=0 the slave expects chip-select to be deasserted between every byte, but Linux `spidev` holds CS low for the whole 28-byte `xfer2`. *Verify* on the bench; the usual fix is **mode 3** (CPOL=1, CPHA=1) on both sides. Separately, the DMA ring never realigns on CS, so one lost byte desynchronises every later frame (they all fail CRC → ports go stale → controllers disconnect). | Use mode 3; re-arm the DMA on CS rising edge (GPIO IRQ on CSn) or scan for the `WU` magic. |
| F5 | High | Hardware, Joybus electrical (spec §4 Sheet 3) | Each line gets an extra **1 kΩ pull-up to `3V3_LOG`**. (a) The console already pulls the line up; in parallel the RP2350 must sink ≈6.6 mA, above its 4 mA default drive. (b) When the Wii is off and the AIO board is powered, the pull-ups **back-power the unpowered Hollywood pins** through their protection diodes. The QSB README says "preserve one pull-up", which contradicts the spec. | No local pull-up, or a weak one to `3V3_WII` (FFC-2 pin 19). Firmware must keep lines released (input) while `WII_3V3_SENSE` is low; give the RP2350 a sense input. Set 8–12 mA drive if a pull-up remains. Remove `gpio_pull_up()` in firmware. |
| F6 | High | Hardware, HDMI | Mini-HDMI pin 18 (**+5 V to sink**) is not in the spec. Many displays will not detect the source or power the EDID EEPROM without it. Also check DDC order: on Type C, pin 15 = SCL and pin 16 = SDA; the spec lists `DDC_SDA/SCL → pin 15/16`. | Add +5 V via a polyfuse or current-limited switch (≥55 mA) to pin 18; confirm DDC pin order. |
| F7 | High | Video/audio scope | The spec sends I2S audio to HDMI, but HSTX output in the repo is DVI (no data islands). HDMI audio requires TERC4 data-island encoding: a substantial firmware task. Analog audio is explicitly excluded, so if HDMI audio slips, **the console has no audio**. | Keep a fallback (stock A/V-out or an I2S DAC + 3.5 mm footprint), or treat audio as a Stage 2 exit gate. Evaluate reusing picoAVE (check its license against MIT) before writing capture from scratch. |
| F8 | High | USB hub | The `USB2514B` needs `VBUS_DET` from the **active upstream**. The `TS3USB221` muxes switch only D+/D−; the spec routes no VBUS sense for either upstream (Wii or Pi). The hub's self-powered 5 V must not back-feed the Wii's USB VBUS. | Drive `VBUS_DET` from `SEL` logic (Wii VBUS when SEL=0, Pi host flag when SEL=1); add back-feed blocking. |
| F9 | Medium | Power sizing | Estimated real load (Section 3) is ≈40 W out / ≈45 W in. A 100 W / 5 A e-marked requirement excludes most chargers and cables. If the STUSB4500 PDO asks for 5 A and the source offers 3 A, it falls back to 5 V and the UVLO keeps the Wii off. | Set PDO3 = 20 V / 3 A (60 W) and PDO2 = 15 V / 3 A (45 W). Any standard 60 W USB-C cable then works. |
| F10 | Medium | USB mux interlock | `WII_3V3_SENSE` must come from a rail that is **off in standby**; some Wii rails stay up in standby (WiiConnect24/LED). *Verify* which rail. The physical power button can still start the Wii while the Pi has the drive mounted (risk register #7). | Choose a standby-off rail. Consider routing the physical button through a gate that is open while `PI_USB_MODE_REQ` is asserted (the button is already on FFC-2 pin 16). |
| F11 | Medium | Pi OTG role switching | Runtime host↔device switching on the Pi Zero 2 W (dwc2) via the ID pin is not reliable in practice; it usually needs driver unbind/rebind or an overlay change. The ID pin is not broken out to a pad. | Prototype the role switch in Stage 1 with a real hub before committing the dual-mux topology. |
| F12 | Medium | Pin maps incomplete | `PI_USB_MODE_REQ`, Wii-off readback, mux-state readback, SWD/RUN GPIOs, STUSB4500 ALERT, and `AVE_AUX` (FFC-1 pin 21) have no assigned pin. `storage_policy.py` needs `wii_off` and `pi_host_mode` signals that have no hardware source. | Proposed maps in Section 5. |
| F13 | Medium | Network architecture | See Section 4. The Pi AX88772 gadget is the highest-risk item in Stage 1 and couples networking to Linux boot time and to the shared 2.4 GHz radio used by four Bluetooth controllers. | Recommendation in Section 4. |
| F14 | Low | Bench pin conflict | On a Pico 2, HSTX is only on GPIO12–19, which overlaps the bench SPI default GPIO16–19. Milestones 2A and 2B cannot run in one image on the bench. | Move bench SPI to GPIO0–3 (SPI0) or GPIO4–7. |
| F15 | Low | Joybus origin | The origin (`0x41`) reply uses live stick values; if a stick is held during probe, the console calibrates around it. Probe reply `09 00 03` reports the origin/rumble status bits set. *Verify* against a real controller capture. | Send centred origin values; capture a real pad's reply. |
| F16 | Low | Docs | The spec header targets `RVO-CPU-01 / RVO-CPU-10`, while the README defers `-10`. The BOM CSV omits parts named in the spec (`SMBJ22A`, `BAT54C`, `BSS138` ×4+, `USBLC6-*`, `B540C`, crystals, inductors). Designator gaps (`U4`, `U10`, `U11`). | Align the headers; add those lines with `Status=Specification only`. |
| F17 | Low | Fan PWM | Open-drain `BSS138` inverts the PWM: 100 % GPIO duty = fan stopped. The thermal adapter must invert. Fail-safe should be "GPIO released = full speed" (the Noctua input pulls high internally, so that holds when the Pi is not driving it). | Document the inversion in the thermal adapter. |

## 2. Reference material moved

The diagrams, power budget, network comparison, pin maps, USB topology, Joybus diagram, and order of work that used to follow here are maintained in [architecture.md](architecture.md), together with the decision log and the prior-art survey. This file is kept as the historical record of the 2026-12 audit.
