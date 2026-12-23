import json
import sys
import unittest
from pathlib import Path

software_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(software_root / "tools"))
from stage1_network import (  # noqa: E402
    NetworkSetupError,
    configure,
    parse_shared_address,
)


class NetworkSetupTests(unittest.TestCase):
    class Runner:
        def __init__(self, *, routes=None, wifi_address="192.168.1.23/24", profiles=""):
            self.routes = routes if routes is not None else [{"dev": "wlan0"}]
            self.wifi_address = wifi_address
            self.profiles = profiles
            self.calls = []

        def __call__(self, arguments):
            command = list(arguments)
            self.calls.append(command)
            if command[:3] == ["nmcli", "-g", "GENERAL.TYPE"]:
                return "wifi" if command[-1] == "wlan0" else "ethernet"
            if command[:3] == ["nmcli", "-g", "GENERAL.STATE"]:
                return "100 (connected)"
            if command[:4] == ["ip", "-j", "-4", "route"]:
                return json.dumps(self.routes)
            if command[:4] == ["ip", "-j", "link", "show"]:
                return json.dumps([{"ifname": "usb0"}])
            if command[:4] == ["ip", "-j", "-4", "address"]:
                return json.dumps(
                    [
                        {
                            "ifname": "wlan0",
                            "addr_info": [
                                {
                                    "family": "inet",
                                    "local": self.wifi_address.split("/")[0],
                                    "prefixlen": int(self.wifi_address.split("/")[1]),
                                }
                            ],
                        }
                    ]
                )
            if command == ["nmcli", "-g", "NAME", "connection", "show"]:
                return self.profiles
            if command[:4] == ["nmcli", "-g", "connection.type", "connection"]:
                return "802-3-ethernet"
            if command[:2] == ["nmcli", "connection"]:
                return ""
            raise AssertionError(f"Unexpected command: {command}")

    def test_preview_uses_shared_nat_without_mutating_connections(self):
        runner = self.Runner()

        commands = configure(
            wifi_interface="wlan0",
            gadget_interface="usb0",
            profile_name="wii-mini-shared",
            shared_address="10.77.0.1/24",
            apply=False,
            runner=runner,
        )

        self.assertEqual(commands[-1], ["nmcli", "connection", "up", "wii-mini-shared"])
        self.assertIn("shared", commands[0])
        self.assertIn("ipv4.never-default", commands[0])
        mutating_calls = [
            command
            for command in runner.calls
            if command[:3] in (
                ["nmcli", "connection", "add"],
                ["nmcli", "connection", "modify"],
                ["nmcli", "connection", "up"],
            )
        ]
        self.assertEqual(mutating_calls, [])

    def test_overlapping_subnet_is_rejected(self):
        with self.assertRaisesRegex(NetworkSetupError, "overlaps"):
            configure(
                wifi_interface="wlan0",
                gadget_interface="usb0",
                profile_name="wii-mini-shared",
                shared_address="192.168.1.1/24",
                apply=False,
                runner=self.Runner(),
            )

    def test_wifi_must_remain_the_default_route(self):
        runner = self.Runner(routes=[{"dev": "usb0"}])

        with self.assertRaisesRegex(NetworkSetupError, "default route"):
            configure(
                wifi_interface="wlan0",
                gadget_interface="usb0",
                profile_name="wii-mini-shared",
                shared_address="10.77.0.1/24",
                apply=False,
                runner=runner,
            )

    def test_apply_updates_and_activates_profile(self):
        runner = self.Runner()

        configure(
            wifi_interface="wlan0",
            gadget_interface="usb0",
            profile_name="wii-mini-shared",
            shared_address="10.77.0.1/24",
            apply=True,
            runner=runner,
        )

        self.assertTrue(any(command[1:3] == ["connection", "add"] for command in runner.calls))
        self.assertIn(["nmcli", "connection", "up", "wii-mini-shared"], runner.calls)

    def test_shared_address_requires_valid_network_host(self):
        with self.assertRaises(NetworkSetupError):
            parse_shared_address("10.77.0.255/24")
        with self.assertRaises(NetworkSetupError):
            parse_shared_address("10.77.0.1/30")


if __name__ == "__main__":
    unittest.main()
