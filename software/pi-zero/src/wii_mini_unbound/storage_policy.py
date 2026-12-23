"""Fail-closed policy for switching and mounting internal USB storage.

Hardware-specific adapters translate verified board signals into
``StorageSignals``. Unknown or unavailable readings never authorize access.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class StorageSignals:
    wii_off: bool | None
    pi_host_mode: bool | None
    drive_mounted: bool | None
    fresh: bool | None


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def _require_fresh_signals(signals: StorageSignals) -> Decision | None:
    if signals.fresh is not True:
        return Decision(False, "Hardware signal snapshot is not confirmed fresh")
    return None


def authorize_host_mode_request(signals: StorageSignals) -> Decision:
    freshness = _require_fresh_signals(signals)
    if freshness:
        return freshness
    if signals.wii_off is not True:
        return Decision(False, "Wii-off state is not confirmed")
    if signals.pi_host_mode not in (True, False):
        return Decision(False, "Current USB host mode is not confirmed")
    if signals.drive_mounted is not False:
        return Decision(False, "Drive must be confirmed unmounted before switching USB role")
    return Decision(True, "Safe to request Pi host mode")


def authorize_mount(signals: StorageSignals) -> Decision:
    freshness = _require_fresh_signals(signals)
    if freshness:
        return freshness
    if signals.wii_off is not True:
        return Decision(False, "Wii-off state is not confirmed")
    if signals.pi_host_mode is not True:
        return Decision(False, "Pi host mode is not confirmed")
    if signals.drive_mounted is not False:
        return Decision(False, "Drive must be confirmed unmounted before mounting")
    return Decision(True, "Safe to mount the drive")


def authorize_unmount(signals: StorageSignals) -> Decision:
    freshness = _require_fresh_signals(signals)
    if freshness:
        return freshness
    if signals.wii_off is not True:
        return Decision(False, "Wii-off state is not confirmed")
    if signals.pi_host_mode is not True:
        return Decision(False, "Pi host mode is not confirmed")
    if signals.drive_mounted is not True:
        return Decision(False, "Mounted state is not confirmed")
    return Decision(True, "Safe to request unmount")


def authorize_console_mode_request(signals: StorageSignals) -> Decision:
    freshness = _require_fresh_signals(signals)
    if freshness:
        return freshness
    if signals.wii_off is not True:
        return Decision(False, "Wii-off state is not confirmed")
    if signals.pi_host_mode is not True:
        return Decision(False, "Pi host mode is not confirmed")
    if signals.drive_mounted is not False:
        return Decision(False, "Drive must be confirmed unmounted before switching USB role")
    return Decision(True, "Safe to request console USB mode")


def authorize_wii_power_on(signals: StorageSignals) -> Decision:
    freshness = _require_fresh_signals(signals)
    if freshness:
        return freshness
    if signals.wii_off is not True:
        return Decision(False, "Wii-off state is not confirmed")
    if signals.pi_host_mode is not False:
        return Decision(False, "Console USB mode is not confirmed")
    if signals.drive_mounted is not False:
        return Decision(False, "Drive must be confirmed unmounted before powering on the Wii")
    return Decision(True, "Safe to request Wii power-on")
