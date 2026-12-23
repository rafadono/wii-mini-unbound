# RP2350B Firmware

The host-independent protocol core is in `src/controller_protocol.c`, `src/joybus_report.c`, and `src/joybus_wire.c`. It validates the Pi's v1 28-byte frame (magic `WU`, CRC-16/CCITT), maps canonical button/axis state to an 8-byte GameCube controller report, and packs Joybus response bits. Host tests check the decoder, report conversion, response stop bits, and PIO FIFO word packing.

The initial Pi-side bridge uses SDL GameController mappings to normalize supported Bluetooth HID devices and sends the latest state for ports 0–3 over SPI0. The SPI mode-0, 1 MHz settings are provisional bench defaults. On the final RP2350B design, the specification assigns SPI0 to GPIO32–35; an off-the-shelf Pico 2 uses different exposed GPIOs, so bench wiring must be mapped separately.

`src/controller_link_probe.c` is a Pico SDK firmware target that receives these frames as an SPI0 slave and reports decoded state over USB serial. `src/joybus_emulator.c` is a separate four-port Joybus PIO target: it uses four state machines for independent data lines and handles probe, origin, and standard mode-3 poll requests. It rejects stale controller state and has no serial logging in the time-sensitive path. The four-port board pin profile assigns RP2350B GPIO28–31 to Wii Mini ports 1–4 and GPIO32–35 to SPI0, respectively. Ports 1 and 4 have documented test pads; ports 2 and 3 require board-specific identification beside the GPU before the QSB can be released. `src/hstx_colorbar.c` is an HSTX-only 640x480 RGB332 color-bar test, adapted from Raspberry Pi's BSD-3-Clause pico-examples encoder logic; its notice is in `LICENSES/BSD-3-Clause.txt`. AVE capture/genlock and additional Joybus report modes are not implemented.

The default PIO and SPI pins are Pico 2 bench prototypes. Joybus uses an open-drain-style output (drive low or release); verify the external pull-up, voltage compatibility, edge timing, command coverage, SPI recovery, and all four controller mappings with a logic analyzer before connecting it to a console. The four-port board pin map is defined in `rp2350b-four-port.cmake`; GPIO16–19 remain the Pico 2 bench defaults for SPI0 and GPIO8–11 for Joybus.

Build the portable protocol tests on a host with a C11 compiler:

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic \
  -Ifirmware/rp2350/include \
  firmware/rp2350/src/controller_protocol.c \
  firmware/rp2350/src/joybus_report.c \
  firmware/rp2350/src/joybus_wire.c \
  firmware/rp2350/tests/test_controller_protocol.c \
  -o /tmp/wii-controller-protocol-test
/tmp/wii-controller-protocol-test
```

The firmware uses Pico SDK 2.x. Configure `PICO_SDK_PATH` and build the bench defaults with `cmake -S firmware/rp2350 -B build/rp2350 -DPICO_BOARD=pico2`, then `cmake --build build/rp2350`. To build with the intended GPIO assignments, load `rp2350b-four-port.cmake` as the initial cache: `cmake -S firmware/rp2350 -B build/rp2350b -C firmware/rp2350/rp2350b-four-port.cmake`, then `cmake --build build/rp2350b`. That file only assigns GPIOs; it does not define the final board's flash, reset, or other SDK board settings, and CMake still defaults to the Pico 2 board unless an appropriate `PICO_BOARD` is supplied. Stage 2 remains open until the target builds, SPI framing and Joybus timing/command responses pass logic-analyzer tests, all four board routes are continuity-verified, and measured latency and loss meet a pre-agreed target. HDMI/HSTX output, AVE capture/genlock, and console compatibility are separate hardware gates.
