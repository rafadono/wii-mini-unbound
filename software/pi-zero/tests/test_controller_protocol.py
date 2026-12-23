import sys
import unittest
from pathlib import Path

software_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(software_root / "src"))
from wii_mini_unbound.controller_protocol import (  # noqa: E402
    Button,
    GamepadState,
    decode_frame,
    encode_frame,
    normalize_axis,
    normalize_trigger,
)


class ControllerProtocolTests(unittest.TestCase):
    def test_round_trip_preserves_fourth_port_state(self):
        state = GamepadState(
            sequence=65535,
            timestamp_us=0xFFFFFFFF,
            port=3,
            connected=True,
            buttons=int(Button.A | Button.DPAD_LEFT),
            left_x=-32768,
            left_y=32767,
            right_x=-1234,
            right_y=4321,
            left_trigger=12345,
            right_trigger=65535,
        )

        self.assertEqual(decode_frame(encode_frame(state)), state)

    def test_bad_crc_and_wrong_frame_size_are_rejected(self):
        frame = bytearray(encode_frame(GamepadState(connected=True)))
        frame[10] ^= 0x80

        with self.assertRaisesRegex(ValueError, "CRC"):
            decode_frame(bytes(frame))
        with self.assertRaisesRegex(ValueError, "exactly"):
            decode_frame(bytes(frame[:-1]))

    def test_out_of_range_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "port"):
            GamepadState(port=4)
        with self.assertRaisesRegex(ValueError, "left_x"):
            GamepadState(left_x=32768)

    def test_normalization_clamps_sticks_and_scales_triggers(self):
        self.assertEqual(normalize_axis(-50000), -32768)
        self.assertEqual(normalize_axis(50000), 32767)
        self.assertEqual(normalize_trigger(-1), 0)
        self.assertEqual(normalize_trigger(0), 0)
        self.assertEqual(normalize_trigger(32767), 65535)


if __name__ == "__main__":
    unittest.main()
