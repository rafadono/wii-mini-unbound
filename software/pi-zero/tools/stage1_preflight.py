#!/usr/bin/env python3
"""Read-only preflight checks for the Pi Zero 2 W Stage 1 setup."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


def classify_wifi_default_route(address_json: str, route_json: str) -> Check:
    try:
        links = json.loads(address_json)
        routes = json.loads(route_json)
    except json.JSONDecodeError as error:
        return Check("Wi-Fi default route", "BLOCKED", f"Could not parse ip JSON: {error}")

    wifi_interfaces = set()
    for link in links:
        name = link.get("ifname", "")
        flags = link.get("flags", [])
        state = link.get("operstate", "")
        if name.startswith(("wlan", "wl")) and ("UP" in flags or state == "UP"):
            wifi_interfaces.add(name)

    for route in routes:
        if route.get("dst", "default") == "default" and route.get("dev") in wifi_interfaces:
            return Check("Wi-Fi default route", "PASS", f"Default route uses {route['dev']}")

    if not wifi_interfaces:
        return Check("Wi-Fi default route", "FAIL", "No active Wi-Fi interface was found")
    return Check("Wi-Fi default route", "FAIL", "No default route uses an active Wi-Fi interface")


def classify_root_mount(output: str) -> Check:
    fields = output.strip().split(None, 1)
    if len(fields) != 2:
        return Check("Root filesystem mode", "BLOCKED", "findmnt returned no filesystem and mount options")

    filesystem, option_text = fields
    options = set(option_text.split(","))
    if "ro" in options:
        return Check("Root filesystem mode", "PASS", f"Root filesystem ({filesystem}) is mounted read-only")
    if filesystem == "overlay":
        return Check(
            "Root filesystem mode",
            "WARN",
            "Root uses overlayfs; verify the upper layer is volatile and does not persist across power loss",
        )
    return Check("Root filesystem mode", "FAIL", f"Root filesystem ({filesystem}) is writable")


def inspect_usb_gadgets(configfs_root: Path) -> Check:
    if not configfs_root.is_dir():
        return Check("USB gadget", "FAIL", f"USB gadget configfs directory not found: {configfs_root}")

    try:
        gadgets = [path for path in configfs_root.iterdir() if path.is_dir()]
        active = []
        for gadget in gadgets:
            udc = (gadget / "UDC").read_text(encoding="utf-8").strip()
            if udc:
                vendor = (gadget / "idVendor").read_text(encoding="utf-8").strip()
                product = (gadget / "idProduct").read_text(encoding="utf-8").strip()
                active.append(f"{gadget.name} ({vendor}:{product}, UDC {udc})")
    except OSError as error:
        return Check("USB gadget", "BLOCKED", f"Could not read gadget configfs: {error}")

    if not active:
        return Check("USB gadget", "FAIL", "No USB gadget is bound to a USB device controller")
    return Check(
        "USB gadget",
        "PASS",
        f"Active gadget found: {'; '.join(active)}. This does not prove AX88772 compatibility.",
    )


def run_readonly_command(arguments: list[str]) -> tuple[str | None, str | None]:
    try:
        result = subprocess.run(
            arguments,
            capture_output=True,
            check=False,
            text=True,
            timeout=5,
        )
    except FileNotFoundError:
        return None, f"Required command not found: {arguments[0]}"
    except subprocess.TimeoutExpired:
        return None, f"Command timed out: {' '.join(arguments)}"

    if result.returncode != 0:
        detail = result.stderr.strip() or f"Command exited with status {result.returncode}"
        return None, detail
    return result.stdout.strip(), None


def command_check(name: str, arguments: list[str], success_detail: str) -> Check:
    output, error = run_readonly_command(arguments)
    if error:
        return Check(name, "BLOCKED", error)
    if output != "active":
        return Check(name, "FAIL", f"Service state is {output or 'empty'}")
    return Check(name, "PASS", success_detail)


def run_checks() -> list[Check]:
    address_json, address_error = run_readonly_command(["ip", "-j", "address", "show"])
    route_json, route_error = run_readonly_command(["ip", "-j", "route", "show", "default"])
    if address_error or route_error:
        detail = address_error or route_error or "Unknown ip command error"
        network_check = Check("Wi-Fi default route", "BLOCKED", detail)
    else:
        network_check = classify_wifi_default_route(address_json or "", route_json or "")

    mount_output, mount_error = run_readonly_command(
        ["findmnt", "-n", "-o", "FSTYPE,OPTIONS", "--target", "/"]
    )
    mount_check = (
        Check("Root filesystem mode", "BLOCKED", mount_error)
        if mount_error
        else classify_root_mount(mount_output or "")
    )

    return [
        network_check,
        inspect_usb_gadgets(Path("/sys/kernel/config/usb_gadget")),
        mount_check,
        command_check("SSH service", ["systemctl", "is-active", "ssh"], "OpenSSH service is active"),
        Check(
            "AX88772 compatibility",
            "BLOCKED",
            "Requires enumeration and a data-transfer test with the target Wii; Pi-side gadget status is insufficient.",
        ),
    ]


def main() -> int:
    checks = run_checks()
    for check in checks:
        print(f"{check.status:7} {check.name}: {check.detail}")

    if any(check.status == "FAIL" for check in checks):
        return 1
    if any(check.status == "BLOCKED" for check in checks):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
