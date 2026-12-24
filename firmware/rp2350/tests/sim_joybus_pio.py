"""Cycle-level simulation of src/joybus.pio against Joybus waveforms.

Assembles the PIO program and runs it in an instruction-level PIO emulator:

* RX: console commands (with +/-5 % bit-cell tolerance) must produce one RX
  FIFO word per byte followed by the end-of-command marker, and a malformed
  fragment must not misalign the next command.
* TX: packed responses must produce 1 us / 3 us low pulses in a 4 us cell,
  N x 8 data bits plus one stop bit.

Requires: pip install adafruit-circuitpython-pioasm rp2040-pio-emulator
Run from the repository root: python firmware/rp2350/tests/sim_joybus_pio.py
This checks timing logic only; it is not a substitute for a logic analyzer.
"""


import pathlib
import sys

import adafruit_pioasm
from pioemu import State, emulate

PIO_SOURCE = pathlib.Path(__file__).resolve().parents[1] / "src" / "joybus.pio"
CYCLES_PER_US = 8  # joybus_emulator.c clocks the state machines at 8 MHz
END_OF_COMMAND = 0xFFFFFFFF


def load_program() -> tuple[list[int], dict[str, int], dict[str, int]]:
    # adafruit_pioasm does not know .public; it does not change the encoding.
    lines = [
        line for line in PIO_SOURCE.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith(".public")
    ]
    source = "\n".join(lines)
    program = adafruit_pioasm.Program(source)

    labels: dict[str, int] = {}
    index = 0
    for line in lines:
        text = line.split(";")[0].strip()
        if not text or text.startswith("."):
            continue
        if text.endswith(":"):
            labels[text[:-1]] = index
            continue
        index += 1

    config = {
        "side_set_base": 0,
        "side_set_count": 1,
        "jmp_pin": 0,
        "set_base": 0,
        "set_count": 1,
        "wrap_target": program.pio_kwargs["wrap_target"],
        "wrap_top": program.pio_kwargs["wrap"],
    }
    return list(program.assembled), labels, config


def bit_cells(bits: list[int], scale: float) -> list[int]:
    levels: list[int] = []
    for bit in bits:
        low_us, high_us = (1, 3) if bit else (3, 1)
        levels += [0] * round(low_us * CYCLES_PER_US * scale)
        levels += [1] * round(high_us * CYCLES_PER_US * scale)
    return levels


def console_command(data: list[int], scale: float) -> list[int]:
    bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]
    # Console stop bit: 1 us low, then the line idles high.
    return bit_cells(bits, scale) + [0] * round(CYCLES_PER_US * scale)


def run_rx(ops, labels, config, scale: float) -> list[int]:
    idle = [1] * 200
    line = [1] * 40
    line += console_command([0x40, 0x03, 0x00], scale) + idle
    line += console_command([0x00], scale) + idle
    line += bit_cells([1, 0, 1, 1, 0], scale) + idle  # malformed fragment
    line += console_command([0x41], scale) + idle
    line += console_command([0xFF], scale) + idle

    def line_level(clock: int) -> int:
        return line[clock] if clock < len(line) else 1

    received: list[int] = []
    for _, after in emulate(
        ops,
        stop_when=lambda _op, state: state.clock >= len(line) - 1,
        input_source=line_level,
        auto_push=True,
        push_threshold=8,
        shift_isr_right=False,
        initial_state=State(program_counter=labels["listen"]),
        **config,
    ):
        while after.receive_fifo:
            received.append(after.receive_fifo.popleft())
    return received


def pack(response: list[int]) -> tuple[list[int], list[int]]:
    """Mirror of wii_joybus_pack_response() for the simulation input."""
    bits = [(byte >> (7 - i)) & 1 for byte in response for i in range(8)] + [1]
    words = [(len(bits) - 1) << 24]
    for i, bit in enumerate(bits[:24]):
        words[0] |= bit << (23 - i)
    rest = bits[24:]
    while rest:
        word = 0
        for i, bit in enumerate(rest[:32]):
            word |= bit << (31 - i)
        words.append(word)
        rest = rest[32:]
    return words, bits


def always_high(_clock: int) -> int:
    return 1


def run_tx(ops, labels, config, response: list[int]) -> tuple[bool, str]:
    words, bits = pack(response)
    state = State(program_counter=labels["transmit"])
    state.transmit_fifo.extend(words)

    levels: list[int] = []
    for before, after in emulate(
        ops,
        stop_when=lambda _op, s: s.program_counter == labels["listen"] and s.clock > 10,
        input_source=always_high,
        auto_pull=True,
        pull_threshold=32,
        shift_osr_right=False,
        initial_state=state,
        **config,
    ):
        # Side-set value 1 = pin driven low; it holds for the instruction.
        level = 0 if (after.pin_values & 1) else 1
        levels.extend([level] * (after.clock - before.clock))

    falling = [i for i in range(1, len(levels)) if levels[i - 1] == 1 and levels[i] == 0]
    if levels and levels[0] == 0:
        falling.insert(0, 0)
    lows = []
    for start in falling:
        end = start
        while end < len(levels) and levels[end] == 0:
            end += 1
        lows.append((end - start) / CYCLES_PER_US)
    decoded = [1 if width < 2 else 0 for width in lows]
    periods = {(b - a) / CYCLES_PER_US for a, b in zip(falling, falling[1:])}

    ok = (
        decoded == bits
        and all(abs(w - (1 if b else 3)) < 0.01 for w, b in zip(lows, decoded))
        and periods <= {4.0}
    )
    return ok, f"{len(decoded)} bits, low widths {sorted(set(lows))} us, periods {sorted(periods)} us"


def main() -> int:
    ops, labels, config = load_program()
    failures = 0
    print(f"joybus.pio: {len(ops)} instructions (limit 32)")
    if len(ops) > 32:
        failures += 1

    expected = [0x40, 0x03, 0x00, END_OF_COMMAND, 0x00, END_OF_COMMAND,
                END_OF_COMMAND, 0x41, END_OF_COMMAND, 0xFF, END_OF_COMMAND]
    for scale in (0.95, 1.0, 1.05):
        received = run_rx(ops, labels, config, scale)
        ok = received == expected
        failures += not ok
        shown = ["END" if v == END_OF_COMMAND else f"{v:02X}" for v in received]
        print(f"RX bit cell {4 * scale:.2f} us: {'OK' if ok else 'FAIL'} {shown}")

    for response in ([0x09, 0x00, 0x03],
                     [0x05, 0x81, 0x00, 0x00, 0x7B, 0x6F, 0x30, 0xFF],
                     [0xA5] * 10):
        ok, detail = run_tx(ops, labels, config, response)
        failures += not ok
        print(f"TX {len(response)} bytes: {'OK' if ok else 'FAIL'} {detail}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
