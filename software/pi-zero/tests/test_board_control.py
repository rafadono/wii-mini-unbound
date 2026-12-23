import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wii_mini_unbound.board_control import (  # noqa: E402
    BoardControlConfig,
    BoardControlError,
    BoardController,
)
from wii_mini_unbound.storage_policy import StorageSignals  # noqa: E402


class FakePowerAdapter:
    def __init__(self, signals: StorageSignals) -> None:
        self.signals = signals
        self.events: list[tuple[str, int]] = []

    def read_signals(self) -> StorageSignals:
        return self.signals

    def pulse_power(self, duration_ms: int) -> None:
        self.events.append(("power", duration_ms))

    def pulse_reset(self, duration_ms: int) -> None:
        self.events.append(("reset", duration_ms))


class BoardControlTests(unittest.TestCase):
    def test_power_on_blocked_when_drive_mounted_or_pi_host_mode(self):
        adapter = FakePowerAdapter(
            StorageSignals(wii_off=True, pi_host_mode=True, drive_mounted=True, fresh=True)
        )
        ctrl = BoardController(adapter)
        with self.assertRaises(BoardControlError):
            ctrl.power_on()
        self.assertEqual(adapter.events, [])

    def test_power_on_succeeds_in_safe_console_mode(self):
        now = [10.0]
        adapter = FakePowerAdapter(
            StorageSignals(wii_off=True, pi_host_mode=False, drive_mounted=False, fresh=True)
        )
        ctrl = BoardController(adapter, BoardControlConfig(power_pulse_ms=300, cooldown_s=2.0), monotonic=lambda: now[0])
        ctrl.power_on()
        self.assertEqual(adapter.events, [("power", 300)])

        now[0] = 10.5
        with self.assertRaises(BoardControlError):
            ctrl.power_on()

    def test_reset_requires_wii_on_and_unmounted_drive(self):
        adapter = FakePowerAdapter(
            StorageSignals(wii_off=False, pi_host_mode=False, drive_mounted=False, fresh=True)
        )
        ctrl = BoardController(adapter, BoardControlConfig(reset_pulse_ms=150))
        ctrl.reset()
        self.assertEqual(adapter.events, [("reset", 150)])

        adapter.signals = StorageSignals(wii_off=True, pi_host_mode=False, drive_mounted=False, fresh=True)
        ctrl_off = BoardController(adapter)
        with self.assertRaises(BoardControlError):
            ctrl_off.reset()

    def test_power_off_requires_fresh_wii_on_state(self):
        adapter = FakePowerAdapter(
            StorageSignals(wii_off=False, pi_host_mode=False, drive_mounted=False, fresh=False)
        )
        ctrl = BoardController(adapter)
        with self.assertRaises(BoardControlError):
            ctrl.power_off()

    def test_out_of_bounds_pulse_config_rejected(self):
        with self.assertRaises(ValueError):
            BoardControlConfig(power_pulse_ms=2000)


if __name__ == "__main__":
    unittest.main()
