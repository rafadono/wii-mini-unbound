# Phase 1 — A Better Wii Mini with Existing Mods

Status: build plan, not yet carried out on hardware. Phase 1 uses only mods and tools that already exist. It produces a usable console quickly and becomes the test bench for Phase 2 (the open HDMI mod). Nothing here requires a custom PCB.

Sources and details for each mod: [architecture.md §2 and §10](architecture.md#2-prior-art-existing-wii-mini-mods-survey-2026-12). Follow each mod's own guide; this page only gives the order, the decisions, and how the mods fit together.

## What you get

| Feature | Mod | Notes |
| --- | --- | --- |
| Homebrew, USB loaders, GameCube games | BlueBomb, Priiloader, d2xl cIOS, USB Loader GX, Nintendont | Software only |
| Online play (Wiimmfi, WiiLink) | **E:** Ethernet Enabler + AX88772 USB adapter, or **W:** restored native Wi-Fi (webhdx kit or the community guide) | Decided by the network test below |
| microSD slot + Reset button | webhdx SDRST kit, or generic wiring to the test points | Reset held at power-on opens Priiloader |
| 480p video | miniRGBii (component) + Wii component cable; optional external component-to-HDMI converter | Replaced by the Phase 2 HDMI mod once it exists |
| Bluetooth controllers | ESP32 dev board (`ESP32-WROOM-32`/`-32UE`) with BlueRetro, wired to GameCube ports 1 and 4 | Combination not yet documented for the Mini; this phase documents it |
| USB-C power | Wii USB-C PD kit (12 V / 15 V, 3 A) | Powers the console only |
| Quiet cooling | Noctua NF-A4x10 5V PWM in place of the stock fan | Fixed speed is acceptable |

Optional in Phase 1: GameCube ports 2 and 3 through abzman's 4-port ESD board (see step 7), wired GameCube controllers through miniGCii's TRRS jacks, and a physical memory card slot through abzman's breakout (Nintendont already emulates memory cards).

Not covered in Phase 1: digital HDMI (Phase 2), internal storage with a hub, and a single integrated board (Phase 3).

## Order of work

1. **Recon (no soldering).** Open the console, confirm the board revision (`RVO-CPU-01` expected), take scaled photos of both sides, and identify:
   - a supply that is **off in standby** and can deliver the ESP32's peaks (~0.5 A at 3.3 V, or a 5 V source feeding the dev board's regulator). Candidates: rear USB VBUS or a switched 3.3 V rail; measure in standby and with the Wii on;
   - the GameCube port 1 and port 4 test pads;
   - space for antennas (ESP32, and two Wi-Fi antennas if option W is chosen).
2. **Softmod and backup.** BlueBomb, Priiloader, full NAND backup (BootMii). Keep the backup off the console.
3. **Network test (decides E or W).** AX88772 USB adapter through a powered hub, Ethernet Enabler, Wiimmfi patch (Priiloader automatic disc patching or USB Loader GX), then play Mario Kart Wii online and try WiiLink.
   - Works: keep **E**. Wi-Fi can come from a travel router in client mode next to the console.
   - Fails, or fully internal Wi-Fi preferred: choose **W**. Follow the community Wi-Fi guide exactly. Installing original Wii IOS without the Wi-Fi card or the Wiini SD patcher **bricks the console**; the guide's software part is still marked "in progress".
4. **System Menu.** miniRGBii and the Wi-Fi restore both need the original Wii System Menu (4.3, matching region) on the Mini. Do it once, after the hardware that requires it is installed, using the Pimp-My-mini guide page that matches your build (`sminstall-nowifi` without the Wi-Fi card, `sminstall-wifi` with it) and the `wiini-sd-patcher` tool.
5. **SDRST** (microSD + Reset). Install the kit or wire to the test points; apply the SD patch from the guide.
6. **miniRGBii** for 480p component video.
7. **BlueRetro on ports 1 and 4 (2 and 3 optional).** For ports 2 and 3, first build abzman's 4-port GameCube ESD board (Unlicense, KiCad and Gerbers in `abzman/wii-mini-boards`) and route all four data lines through it; never connect ports 2 and 3 unprotected. Flash the GameCube build of BlueRetro to the ESP32 dev board. Wire:
   - Joybus data to the port 1 and port 4 test pads, each through a 100 Ω series resistor; no pull-up (the console provides it);
   - power from the standby-off supply found in step 1;
   - GND close to the data pads.
   Check that the console sees each port in Wii and GameCube (Nintendont) games, measure range with the case closed, and verify no current flows into the data lines with the Wii off. Record the ESP32 GPIOs, BlueRetro release, and wiring in this repository.
8. **USB-C kit** in place of the barrel jack, with a 45 W or larger PD charger.
9. **Fan.** Replace the stock fan with the Noctua (constant 5 V, PWM pin left unconnected = full speed, or a fixed resistor/PWM per the fan's documentation).

## What Phase 1 delivers to the next phases

- A softmodded console with the original System Menu, ready for HDMI capture tests (Phase 2).
- Measured facts the later phases depend on: standby-off rail, port 1/4 behaviour with BlueRetro, network path for online play, available space and antenna placement.
- A working console even if Phase 2 or Phase 3 never happen.

## Safety notes

- Work with the console unplugged; desolder lead-free test-point solder with flux as the guides recommend.
- Never connect anything to Joybus lines that pulls them up to an external supply; the console's own pull-up is the only one.
- Keep the NAND backup and know how to restore it before any System Menu or IOS change.
