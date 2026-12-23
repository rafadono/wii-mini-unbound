"""Ordered USB storage operations with injected hardware and drive adapters."""

from typing import Protocol

from .storage_policy import (
    Decision,
    StorageSignals,
    authorize_console_mode_request,
    authorize_host_mode_request,
    authorize_mount,
    authorize_unmount,
)


class HardwareAdapter(Protocol):
    def read_signals(self) -> StorageSignals: ...

    def request_pi_host_mode(self) -> None: ...

    def request_console_mode(self) -> None: ...


class DriveAdapter(Protocol):
    def mount(self) -> None: ...

    def unmount(self) -> None: ...


class StorageSafetyError(RuntimeError):
    pass


class StorageCoordinator:
    def __init__(self, hardware: HardwareAdapter, drive: DriveAdapter) -> None:
        self._hardware = hardware
        self._drive = drive

    def mount_for_transfer(self) -> None:
        self._require(authorize_host_mode_request(self._hardware.read_signals()))
        self._hardware.request_pi_host_mode()

        before_mount = self._hardware.read_signals()
        self._require(authorize_mount(before_mount))
        self._drive.mount()

        mounted = self._hardware.read_signals()
        if (
            mounted.fresh is not True
            or mounted.wii_off is not True
            or mounted.pi_host_mode is not True
            or mounted.drive_mounted is not True
        ):
            raise StorageSafetyError("Mounted state was not confirmed in a fresh safe snapshot")

    def unmount_and_restore_console_mode(self) -> None:
        self._require(authorize_unmount(self._hardware.read_signals()))
        self._drive.unmount()

        before_switch = self._hardware.read_signals()
        self._require(authorize_console_mode_request(before_switch))
        self._hardware.request_console_mode()

        restored = self._hardware.read_signals()
        if (
            restored.fresh is not True
            or restored.wii_off is not True
            or restored.pi_host_mode is not False
            or restored.drive_mounted is not False
        ):
            raise StorageSafetyError("Console USB mode was not confirmed in a fresh safe snapshot")

    @staticmethod
    def _require(decision: Decision) -> None:
        if not decision.allowed:
            raise StorageSafetyError(decision.reason)
