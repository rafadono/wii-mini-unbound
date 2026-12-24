# Phase 2 — Open HDMI Mod for the Wii Mini

Status: concept. No schematic or PCB yet; feasibility on a real Wii Mini is the first milestone.

**Goal:** a small open board that taps the Wii Mini's digital video and audio at the `AVE-RVL` encoder and outputs 480p over HDMI using the RP2350's HSTX peripheral. No HDMI mod exists for the Wii Mini today (AVE-HDMI and Wii Dual exclude it; picoAVE and GCVideo target the regular Wii), so this is the project's main contribution. It is useful on its own, with or without the Phase 3 all-in-one board.

## Scope

| Item | Plan |
| --- | --- |
| Input | `AVE-RVL` digital bus at 1.8 V: YCbCr D0–D7, `VCLK`, `CSYNC`, I2S `BCLK`/`LRCLK`/`DATA`, `AUX` (pinout references: picoAVE, miniRGBii, the spec's FFC-1 map) |
| Level shifting | `SN74AVC16T245` (1.8 V → 3.3 V, `Ioff` so an unpowered side is not back-fed) |
| MCU | `RP2350A` (QFN-60). About 25 signals are needed (AVE 14, HSTX 8, HPD/DDC 3), which fits its 30 GPIO; the larger `RP2350B` is only needed on the Phase 3 board |
| Output | HDMI or Mini-HDMI connector: 8 × 240 Ω on the TMDS lines, ESD, +5 V on pin 18 through a polyfuse, HPD divider, DDC level shifting |
| Audio | HDMI audio (TERC4 data islands) is the target; an I2S DAC footprint is the fallback |
| Power | From a Wii rail that is off in standby (identified in Phase 1); ~0.15 A at 3.3 V plus ≥55 mA at 5 V for HDMI pin 18 |
| Board | Small 4-layer board for 100 Ω TMDS pairs, mounted near the `AVE-RVL`; connector exit through a small case cutout (location TBD in Milestone H4). [miniRGBii](https://github.com/Wii-Mini-Hacking/miniRGBii)'s KiCad board (TAPR OHL) shows a proven mounting position next to the `AVE-RVL`; use it as a mechanical reference only |
| Firmware | `firmware/rp2350` (MIT). `src/hstx_colorbar.c` is the starting point. picoAVE (GPL-3.0) is a reference only; adapting its code would make that firmware GPL-3.0 |

## Milestones

1. **H0 — HSTX output on the bench:** Pico 2 + Mini-HDMI breakout, stable 480p colour bars on several displays (`wii_hstx_colorbar`).
2. **H1 — Feasibility on the real Wii Mini (go/no-go):** wire the `AVE-RVL` digital bus through a `74AVC16T245` breakout to the Pico 2 and show the console's image over HDMI. Document the pins, signal levels, and timings measured. **If this fails**, record why; the project falls back to component video (miniRGBii) and Phase 3 is re-evaluated.
3. **H2 — Stable video:** full-quality capture, sync/genlock (`CLOCK_GPIN0`, or an external clock generator if needed), 240p/480i/480p handling as the console outputs them.
4. **H3 — Audio:** HDMI audio (TERC4) or the I2S DAC fallback.
5. **H4 — Board design:** schematic, 4-layer layout, connector and mechanical exit, installation pads; ERC/DRC.
6. **H5 — Installation guide and release:** photos, wiring, test procedure, known-good displays.

## Relation to the other phases

- **Phase 1** provides the softmodded console with the original System Menu and the standby-off rail measurement.
- **Phase 3** (optional all-in-one) would absorb this board as its video section (`QSB-Video` + RP2350B in the [specification](../../docs/wii_mini_aio_spec.md)). Keep the pinout and firmware compatible.
