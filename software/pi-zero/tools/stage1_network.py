#!/usr/bin/env python3
"""Opt-in NetworkManager profile for routed USB-gadget sharing over Wi-Fi."""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence


class NetworkSetupError(RuntimeError):
    pass


def validate_interface_name(name: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}", name):
        raise NetworkSetupError(f"Invalid Linux interface name: {name!r}")


def validate_profile_name(name: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", name):
        raise NetworkSetupError(f"Invalid NetworkManager profile name: {name!r}")


def parse_shared_address(value: str) -> ipaddress.IPv4Interface:
    try:
        interface = ipaddress.IPv4Interface(value)
    except ValueError as error:
        raise NetworkSetupError(f"Invalid IPv4 interface address: {value}") from error
    if interface.network.prefixlen > 29 or interface.network.prefixlen < 16:
        raise NetworkSetupError("The shared subnet prefix must be between /16 and /29")
    if interface.ip in (interface.network.network_address, interface.network.broadcast_address):
        raise NetworkSetupError("The shared address must be a usable host address")
    return interface


def build_profile_commands(
    *,
    profile_name: str,
    gadget_interface: str,
    address: ipaddress.IPv4Interface,
    exists: bool,
) -> list[list[str]]:
    validate_profile_name(profile_name)
    validate_interface_name(gadget_interface)
    values = [
        "connection.interface-name",
        gadget_interface,
        "connection.autoconnect",
        "yes",
        "ipv4.method",
        "shared",
        "ipv4.addresses",
        str(address),
        "ipv4.never-default",
        "yes",
        "ipv6.method",
        "disabled",
    ]
    if exists:
        return [["nmcli", "connection", "modify", profile_name, *values]]
    return [
        [
            "nmcli",
            "connection",
            "add",
            "type",
            "ethernet",
            "ifname",
            gadget_interface,
            "con-name",
            profile_name,
            *values,
        ]
    ]


def _run(arguments: Sequence[str]) -> str:
    try:
        result = subprocess.run(
            list(arguments),
            capture_output=True,
            check=False,
            text=True,
            timeout=15,
        )
    except FileNotFoundError as error:
        raise NetworkSetupError(f"Required command not found: {arguments[0]}") from error
    except subprocess.TimeoutExpired as error:
        raise NetworkSetupError(f"Command timed out: {' '.join(arguments)}") from error
    if result.returncode:
        detail = result.stderr.strip() or f"exit status {result.returncode}"
        raise NetworkSetupError(f"{' '.join(arguments)} failed: {detail}")
    return result.stdout.strip()


def _require_connected_wifi(
    interface: str,
    runner: Callable[[Sequence[str]], str],
) -> None:
    device_type = runner(["nmcli", "-g", "GENERAL.TYPE", "device", "show", interface])
    state = runner(["nmcli", "-g", "GENERAL.STATE", "device", "show", interface])
    if device_type != "wifi" or not state.startswith("100"):
        raise NetworkSetupError(f"{interface} must be a connected Wi-Fi device")

    routes = json.loads(runner(["ip", "-j", "-4", "route", "show", "default"]))
    if not any(route.get("dev") == interface for route in routes):
        raise NetworkSetupError(f"The IPv4 default route must use {interface}")


def _require_gadget_interface(
    interface: str,
    runner: Callable[[Sequence[str]], str],
) -> None:
    validate_interface_name(interface)
    link = json.loads(runner(["ip", "-j", "link", "show", "dev", interface]))
    if not link:
        raise NetworkSetupError(f"USB gadget interface was not found: {interface}")
    device_type = runner(["nmcli", "-g", "GENERAL.TYPE", "device", "show", interface])
    if device_type != "ethernet":
        raise NetworkSetupError(f"{interface} is not an Ethernet gadget interface")


def _require_nonoverlapping_subnet(
    wifi_interface: str,
    shared_address: ipaddress.IPv4Interface,
    runner: Callable[[Sequence[str]], str],
) -> None:
    addresses = json.loads(
        runner(["ip", "-j", "-4", "address", "show", "dev", wifi_interface])
    )
    for link in addresses:
        for item in link.get("addr_info", []):
            if item.get("family") != "inet":
                continue
            existing = ipaddress.IPv4Interface(
                f"{item['local']}/{item['prefixlen']}"
            ).network
            if shared_address.network.overlaps(existing):
                raise NetworkSetupError(
                    f"Shared subnet {shared_address.network} overlaps Wi-Fi subnet {existing}"
                )


def _profile_exists(
    profile_name: str,
    runner: Callable[[Sequence[str]], str],
) -> bool:
    profiles = runner(["nmcli", "-g", "NAME", "connection", "show"]).splitlines()
    if profile_name not in profiles:
        return False
    profile_type = runner(
        ["nmcli", "-g", "connection.type", "connection", "show", profile_name]
    )
    if profile_type != "802-3-ethernet":
        raise NetworkSetupError(
            f"Profile {profile_name} exists but is not an Ethernet connection"
        )
    return True


def configure(
    *,
    wifi_interface: str,
    gadget_interface: str,
    profile_name: str,
    shared_address: str,
    apply: bool,
    runner: Callable[[Sequence[str]], str] = _run,
) -> list[list[str]]:
    validate_interface_name(wifi_interface)
    validate_interface_name(gadget_interface)
    validate_profile_name(profile_name)
    if wifi_interface == gadget_interface:
        raise NetworkSetupError("Wi-Fi and USB gadget interfaces must be different")

    address = parse_shared_address(shared_address)
    _require_connected_wifi(wifi_interface, runner)
    _require_gadget_interface(gadget_interface, runner)
    _require_nonoverlapping_subnet(wifi_interface, address, runner)
    exists = _profile_exists(profile_name, runner)
    commands = build_profile_commands(
        profile_name=profile_name,
        gadget_interface=gadget_interface,
        address=address,
        exists=exists,
    )
    commands.append(["nmcli", "connection", "up", profile_name])

    if not apply:
        return commands

    for command in commands:
        runner(command)
    state = runner(["nmcli", "-g", "GENERAL.STATE", "device", "show", gadget_interface])
    if not state.startswith("100"):
        raise NetworkSetupError(f"USB gadget profile did not become active: {state}")
    _require_connected_wifi(wifi_interface, runner)
    return commands


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wifi-interface", required=True)
    parser.add_argument("--gadget-interface", required=True)
    parser.add_argument("--profile-name", default="wii-mini-gadget-shared")
    parser.add_argument("--shared-address", default="10.77.0.1/24")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Create/update and activate the NetworkManager profile; default is preview only",
    )
    arguments = parser.parse_args()

    try:
        commands = configure(
            wifi_interface=arguments.wifi_interface,
            gadget_interface=arguments.gadget_interface,
            profile_name=arguments.profile_name,
            shared_address=arguments.shared_address,
            apply=arguments.apply,
        )
    except (NetworkSetupError, json.JSONDecodeError) as error:
        print(f"BLOCKED: {error}", file=sys.stderr)
        return 2

    for command in commands:
        print(" ".join(command))
    if not arguments.apply:
        print("Preview only; pass --apply to change NetworkManager configuration.")
    print("This configures routed/NAT sharing only; it does not emulate AX88772.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
