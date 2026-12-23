import sys
import unittest
from pathlib import Path

software_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(software_root / "src"))
from wii_mini_unbound.controller_bridge import ControllerBridge  # noqa: E402
from wii_mini_unbound.controller_protocol import GamepadState, decode_frame  # noqa: E402


class ControllerBridgeTests(unittest.TestCase):
    class Source:
        def __init__(self, states):
            self.states = states

        def read(self):
            return self.states

    class Transport:
        def __init__(self):
            self.frames = []

        def send(self, frame):
            self.frames.append(frame)

    def test_sends_four_ports_with_common_timestamp_and_monotonic_sequence(self):
        source = self.Source({0: GamepadState(connected=True, buttons=1)})
        transport = self.Transport()
        bridge = ControllerBridge(
            source,
            transport,
            clock_ns=lambda: 1_234_567_000,
        )

        bridge.send_latest_state()

        states = [decode_frame(frame) for frame in transport.frames]
        self.assertEqual([state.port for state in states], [0, 1, 2, 3])
        self.assertEqual([state.sequence for state in states], [0, 1, 2, 3])
        self.assertEqual(
            [state.timestamp_us for state in states],
            [1_234_567] * 4,
        )
        self.assertTrue(states[0].connected)
        self.assertTrue(all(not state.connected for state in states[1:]))

    def test_rate_must_be_bounded(self):
        with self.assertRaisesRegex(ValueError, "between 1 and 1000"):
            ControllerBridge(self.Source({}), self.Transport(), rate_hz=1001)


if __name__ == "__main__":
    unittest.main()
