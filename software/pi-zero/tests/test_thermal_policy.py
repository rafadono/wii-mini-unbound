import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wii_mini_unbound.thermal_policy import (  # noqa: E402
    ThermalConfig,
    ThermalController,
    ThermalSignals,
    compute_fan_command,
)


class FakeThermalHardware:
    def __init__(self, signals: ThermalSignals) -> None:
        self.signals = signals
        self.applied_pwm: list[int] = []

    def read_signals(self) -> ThermalSignals:
        return self.signals

    def set_fan_pwm(self, pwm_pct: int) -> None:
        self.applied_pwm.append(pwm_pct)


class ThermalPolicyTests(unittest.TestCase):
    def test_stale_or_missing_temp_forces_full_speed_fault(self):
        for signals in (
            ThermalSignals(temp_c=40.0, rpm=2000, fresh=False),
            ThermalSignals(temp_c=40.0, rpm=2000, fresh=None),
            ThermalSignals(temp_c=None, rpm=2000, fresh=True),
            ThermalSignals(temp_c=float("nan"), rpm=2000, fresh=True),
            ThermalSignals(temp_c=150.0, rpm=2000, fresh=True),
        ):
            cmd = compute_fan_command(signals)
            self.assertEqual(cmd.pwm_pct, 100)
            self.assertTrue(cmd.fault)

    def test_fan_curve_clamps_below_min_and_scales_linearly(self):
        cfg = ThermalConfig(temp_min_c=35.0, temp_max_c=65.0, min_pwm_pct=20, max_pwm_pct=80)
        low = compute_fan_command(ThermalSignals(temp_c=30.0, rpm=1500, fresh=True), cfg)
        mid = compute_fan_command(ThermalSignals(temp_c=50.0, rpm=2500, fresh=True), cfg)
        high = compute_fan_command(ThermalSignals(temp_c=65.0, rpm=3500, fresh=True), cfg)
        self.assertEqual(low.pwm_pct, 20)
        self.assertFalse(low.fault)
        self.assertEqual(mid.pwm_pct, 50)
        self.assertEqual(high.pwm_pct, 80)

    def test_overheat_forces_full_speed_and_sets_overheat_flag(self):
        cfg = ThermalConfig(temp_min_c=35.0, temp_max_c=65.0, max_pwm_pct=80, overheat_c=75.0)
        cmd = compute_fan_command(ThermalSignals(temp_c=76.0, rpm=3500, fresh=True), cfg)
        self.assertEqual(cmd.pwm_pct, 100)
        self.assertTrue(cmd.overheat)
        self.assertFalse(cmd.fault)

    def test_stalled_fan_triggers_fault_and_full_speed(self):
        cmd = compute_fan_command(ThermalSignals(temp_c=45.0, rpm=0, fresh=True))
        self.assertEqual(cmd.pwm_pct, 100)
        self.assertTrue(cmd.fault)

    def test_controller_applies_computed_pwm(self):
        hw = FakeThermalHardware(ThermalSignals(temp_c=50.0, rpm=2500, fresh=True))
        ctrl = ThermalController(hw, ThermalConfig(temp_min_c=35.0, temp_max_c=65.0, min_pwm_pct=20, max_pwm_pct=80))
        cmd = ctrl.step()
        self.assertEqual(cmd.pwm_pct, 50)
        self.assertEqual(hw.applied_pwm, [50])

    def test_invalid_config_is_rejected(self):
        with self.assertRaises(ValueError):
            ThermalConfig(temp_min_c=65.0, temp_max_c=35.0)
        with self.assertRaises(ValueError):
            ThermalConfig(min_pwm_pct=90, max_pwm_pct=50)


if __name__ == "__main__":
    unittest.main()
