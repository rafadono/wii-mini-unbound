import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wii_mini_unbound.config import (  # noqa: E402
    ConfigValidationError,
    load_config_dict,
    load_config_file,
)


class ConfigValidationTests(unittest.TestCase):
    def test_defaults_load_from_empty_dict(self):
        cfg = load_config_dict({})
        self.assertEqual(cfg.spi.bus, 0)
        self.assertEqual(cfg.network.wifi_interface, "wlan0")
        self.assertEqual(cfg.thermal.temp_min_c, 35.0)
        self.assertEqual(cfg.board_control.power_pulse_ms, 250)

    def test_unknown_root_or_section_keys_fail(self):
        with self.assertRaises(ConfigValidationError):
            load_config_dict({"unknown": {}})
        with self.assertRaises(ConfigValidationError):
            load_config_dict({"spi": {"bad_field": 1}})

    def test_invalid_network_and_storage_values_fail(self):
        with self.assertRaises(ConfigValidationError):
            load_config_dict({"network": {"shared_cidr": "192.168.77.0/24"}})
        with self.assertRaises(ConfigValidationError):
            load_config_dict({"network": {"wifi_interface": "wlan0", "gadget_interface": "wlan0"}})
        with self.assertRaises(ConfigValidationError):
            load_config_dict({"storage": {"mount_point": "relative/path"}})

    def test_loads_valid_json_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps(
                    {
                        "spi": {"speed_hz": 2_000_000, "rate_hz": 200.0},
                        "thermal": {"temp_min_c": 40.0, "temp_max_c": 70.0},
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config_file(path)
            self.assertEqual(cfg.spi.speed_hz, 2_000_000)
            self.assertEqual(cfg.thermal.temp_max_c, 70.0)


if __name__ == "__main__":
    unittest.main()
