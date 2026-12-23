"""Declarative startup configuration schema and validator for Pi Zero services."""

from dataclasses import dataclass, field
import ipaddress
import json
from pathlib import Path
from typing import Any

from .board_control import BoardControlConfig
from .thermal_policy import ThermalConfig


class ConfigValidationError(ValueError):
    pass


@dataclass(frozen=True)
class SpiBridgeConfig:
    bus: int = 0
    device: int = 0
    speed_hz: int = 1_000_000
    rate_hz: float = 120.0

    def __post_init__(self) -> None:
        if self.bus < 0 or self.device < 0:
            raise ConfigValidationError("SPI bus and device must be non-negative")
        if not (100_000 <= self.speed_hz <= 10_000_000):
            raise ConfigValidationError("SPI speed_hz must be between 100000 and 10000000")
        if not (1.0 <= self.rate_hz <= 500.0):
            raise ConfigValidationError("Controller rate_hz must be between 1 and 500")


@dataclass(frozen=True)
class StorageConfig:
    mount_point: str = "/mnt/wii-storage"
    sftp_chroot: str = "/mnt/wii-storage"
    enable_samba: bool = False

    def __post_init__(self) -> None:
        if not self.mount_point.startswith("/") or self.mount_point == "/":
            raise ConfigValidationError("mount_point must be a non-root absolute POSIX path")
        if not self.sftp_chroot.startswith("/") or self.sftp_chroot == "/":
            raise ConfigValidationError("sftp_chroot must be a non-root absolute POSIX path")


@dataclass(frozen=True)
class NetworkConfig:
    wifi_interface: str = "wlan0"
    gadget_interface: str = "usb0"
    shared_cidr: str = "192.168.77.1/24"

    def __post_init__(self) -> None:
        if not self.wifi_interface or not self.gadget_interface:
            raise ConfigValidationError("Network interface names must be non-empty")
        if self.wifi_interface == self.gadget_interface:
            raise ConfigValidationError("wifi_interface and gadget_interface must differ")
        try:
            iface = ipaddress.IPv4Interface(self.shared_cidr)
        except ValueError as exc:
            raise ConfigValidationError(f"Invalid shared_cidr: {self.shared_cidr}") from exc
        if iface.ip == iface.network.network_address or iface.ip == iface.network.broadcast_address:
            raise ConfigValidationError("shared_cidr host address cannot be network or broadcast")


@dataclass(frozen=True)
class AppConfig:
    spi: SpiBridgeConfig = field(default_factory=SpiBridgeConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    thermal: ThermalConfig = field(default_factory=ThermalConfig)
    board_control: BoardControlConfig = field(default_factory=BoardControlConfig)


def _reject_unknown_keys(section: str, data: dict[str, Any], allowed: set[str]) -> None:
    unknown = sorted(set(data.keys()) - allowed)
    if unknown:
        raise ConfigValidationError(f"Unknown keys in {section}: {', '.join(unknown)}")


def load_config_dict(raw: dict[str, Any]) -> AppConfig:
    if not isinstance(raw, dict):
        raise ConfigValidationError("Top-level configuration must be an object")

    sections = {"spi", "storage", "network", "thermal", "board_control"}
    _reject_unknown_keys("root", raw, sections)

    try:
        spi_data = raw.get("spi", {})
        storage_data = raw.get("storage", {})
        network_data = raw.get("network", {})
        thermal_data = raw.get("thermal", {})
        board_data = raw.get("board_control", {})

        for name, sec in (
            ("spi", spi_data),
            ("storage", storage_data),
            ("network", network_data),
            ("thermal", thermal_data),
            ("board_control", board_data),
        ):
            if not isinstance(sec, dict):
                raise ConfigValidationError(f"Section {name} must be an object")

        return AppConfig(
            spi=SpiBridgeConfig(**spi_data),
            storage=StorageConfig(**storage_data),
            network=NetworkConfig(**network_data),
            thermal=ThermalConfig(**thermal_data),
            board_control=BoardControlConfig(**board_data),
        )
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ConfigValidationError):
            raise
        raise ConfigValidationError(str(exc)) from exc


def load_config_file(path: Path) -> AppConfig:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigValidationError(f"Failed to read configuration file: {exc}") from exc
    return load_config_dict(raw)
