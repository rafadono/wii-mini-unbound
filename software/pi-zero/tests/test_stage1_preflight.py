import json
import sys
import tempfile
import unittest
from pathlib import Path

software_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(software_root / "tools"))
from stage1_preflight import (  # noqa: E402
    classify_root_mount,
    classify_wifi_default_route,
    inspect_usb_gadgets,
)
sys.path.insert(0, str(software_root / "src"))
from wii_mini_unbound.storage_policy import (  # noqa: E402
    StorageSignals,
    authorize_console_mode_request,
    authorize_host_mode_request,
    authorize_mount,
    authorize_unmount,
    authorize_wii_power_on,
)
from wii_mini_unbound.storage_coordinator import (  # noqa: E402
    StorageCoordinator,
    StorageSafetyError,
)


class WifiRouteTests(unittest.TestCase):
    def test_passes_when_default_route_uses_active_wifi(self):
        addresses = json.dumps(
            [
                {"ifname": "wlan0", "flags": ["BROADCAST", "UP"]},
                {"ifname": "usb0", "flags": ["BROADCAST", "UP"]},
            ]
        )
        routes = json.dumps([{"dst": "default", "dev": "wlan0"}])

        result = classify_wifi_default_route(addresses, routes)

        self.assertEqual(result.status, "PASS")

    def test_fails_when_default_route_uses_usb_interface(self):
        addresses = json.dumps([{"ifname": "wlan0", "flags": ["UP"]}])
        routes = json.dumps([{"dst": "default", "dev": "usb0"}])

        result = classify_wifi_default_route(addresses, routes)

        self.assertEqual(result.status, "FAIL")

    def test_blocks_malformed_ip_json(self):
        result = classify_wifi_default_route("{", "[]")

        self.assertEqual(result.status, "BLOCKED")


class RootMountTests(unittest.TestCase):
    def test_read_only_root_passes(self):
        self.assertEqual(classify_root_mount("ext4 ro,relatime").status, "PASS")

    def test_writable_root_fails(self):
        self.assertEqual(classify_root_mount("ext4 rw,relatime").status, "FAIL")

    def test_overlay_root_requires_manual_volatile_layer_check(self):
        result = classify_root_mount("overlay rw,lowerdir=/ro,upperdir=/rw")

        self.assertEqual(result.status, "WARN")
        self.assertIn("volatile", result.detail)


class UsbGadgetTests(unittest.TestCase):
    def test_active_gadget_is_not_mistaken_for_ax88772_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            gadget = Path(directory) / "g1"
            gadget.mkdir()
            (gadget / "UDC").write_text("20980000.usb\n", encoding="utf-8")
            (gadget / "idVendor").write_text("0x1d6b\n", encoding="utf-8")
            (gadget / "idProduct").write_text("0x0104\n", encoding="utf-8")

            result = inspect_usb_gadgets(Path(directory))

        self.assertEqual(result.status, "PASS")
        self.assertIn("does not prove AX88772 compatibility", result.detail)

    def test_unbound_gadget_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            gadget = Path(directory) / "g1"
            gadget.mkdir()
            (gadget / "UDC").write_text("\n", encoding="utf-8")
            (gadget / "idVendor").write_text("0x1d6b\n", encoding="utf-8")
            (gadget / "idProduct").write_text("0x0104\n", encoding="utf-8")

            result = inspect_usb_gadgets(Path(directory))

        self.assertEqual(result.status, "FAIL")


class StoragePolicyTests(unittest.TestCase):
    def test_mount_requires_confirmed_safe_state(self):
        result = authorize_mount(
            StorageSignals(wii_off=True, pi_host_mode=True, drive_mounted=False, fresh=True)
        )

        self.assertTrue(result.allowed)

    def test_unknown_signals_fail_closed(self):
        result = authorize_mount(
            StorageSignals(wii_off=None, pi_host_mode=True, drive_mounted=False, fresh=True)
        )

        self.assertFalse(result.allowed)
        self.assertIn("not confirmed", result.reason)

    def test_stale_snapshot_fails_closed(self):
        result = authorize_mount(
            StorageSignals(wii_off=True, pi_host_mode=True, drive_mounted=False, fresh=False)
        )

        self.assertFalse(result.allowed)
        self.assertIn("fresh", result.reason)

    def test_console_power_on_blocks_host_mode(self):
        result = authorize_host_mode_request(
            StorageSignals(wii_off=False, pi_host_mode=False, drive_mounted=False, fresh=True)
        )

        self.assertFalse(result.allowed)

    def test_unknown_usb_mode_blocks_host_mode_request(self):
        result = authorize_host_mode_request(
            StorageSignals(wii_off=True, pi_host_mode=None, drive_mounted=False, fresh=True)
        )

        self.assertFalse(result.allowed)

    def test_mounted_drive_blocks_usb_role_change(self):
        signals = StorageSignals(wii_off=True, pi_host_mode=True, drive_mounted=True, fresh=True)

        self.assertFalse(authorize_host_mode_request(signals).allowed)
        self.assertFalse(authorize_console_mode_request(signals).allowed)

    def test_unmount_requires_confirmed_mounted_state(self):
        self.assertTrue(
            authorize_unmount(StorageSignals(True, True, True, True)).allowed
        )
        self.assertFalse(
            authorize_unmount(StorageSignals(True, True, None, True)).allowed
        )
        self.assertFalse(
            authorize_unmount(StorageSignals(None, True, True, True)).allowed
        )

    def test_wii_power_on_requires_unmounted_drive_and_console_mode(self):
        signals = StorageSignals(wii_off=True, pi_host_mode=False, drive_mounted=False, fresh=True)

        self.assertTrue(authorize_wii_power_on(signals).allowed)
        self.assertFalse(
            authorize_wii_power_on(
                StorageSignals(wii_off=True, pi_host_mode=True, drive_mounted=True, fresh=True)
            ).allowed
        )


class StorageCoordinatorTests(unittest.TestCase):
    class Hardware:
        def __init__(self, snapshots):
            self.snapshots = iter(snapshots)
            self.calls = []

        def read_signals(self):
            self.calls.append("read")
            return next(self.snapshots)

        def request_pi_host_mode(self):
            self.calls.append("request-host")

        def request_console_mode(self):
            self.calls.append("request-console")

    class Drive:
        def __init__(self, calls, fail_unmount=False):
            self.calls = calls
            self.fail_unmount = fail_unmount

        def mount(self):
            self.calls.append("mount")

        def unmount(self):
            self.calls.append("unmount")
            if self.fail_unmount:
                raise RuntimeError("unmount failed")

    def test_mount_orders_mode_request_confirmation_and_mount(self):
        safe_to_request = StorageSignals(True, False, False, True)
        host_mode_confirmed = StorageSignals(True, True, False, True)
        mounted_confirmed = StorageSignals(True, True, True, True)
        hardware = self.Hardware([safe_to_request, host_mode_confirmed, mounted_confirmed])
        coordinator = StorageCoordinator(hardware, self.Drive(hardware.calls))

        coordinator.mount_for_transfer()

        self.assertEqual(
            hardware.calls,
            ["read", "request-host", "read", "mount", "read"],
        )

    def test_mount_does_not_proceed_when_mux_mode_is_not_confirmed(self):
        safe_to_request = StorageSignals(True, False, False, True)
        mode_not_confirmed = StorageSignals(True, False, False, True)
        hardware = self.Hardware([safe_to_request, mode_not_confirmed])
        coordinator = StorageCoordinator(hardware, self.Drive(hardware.calls))

        with self.assertRaises(StorageSafetyError):
            coordinator.mount_for_transfer()

        self.assertNotIn("mount", hardware.calls)

    def test_console_mode_is_not_requested_when_unmount_fails(self):
        mounted = StorageSignals(True, True, True, True)
        hardware = self.Hardware([mounted])
        coordinator = StorageCoordinator(
            hardware,
            self.Drive(hardware.calls, fail_unmount=True),
        )

        with self.assertRaisesRegex(RuntimeError, "unmount failed"):
            coordinator.unmount_and_restore_console_mode()

        self.assertNotIn("request-console", hardware.calls)

    def test_unmount_then_console_mode_requires_confirmed_states(self):
        mounted = StorageSignals(True, True, True, True)
        unmounted = StorageSignals(True, True, False, True)
        console_mode = StorageSignals(True, False, False, True)
        hardware = self.Hardware([mounted, unmounted, console_mode])
        coordinator = StorageCoordinator(hardware, self.Drive(hardware.calls))

        coordinator.unmount_and_restore_console_mode()

        self.assertEqual(
            hardware.calls,
            ["read", "unmount", "read", "request-console", "read"],
        )


if __name__ == "__main__":
    unittest.main()
