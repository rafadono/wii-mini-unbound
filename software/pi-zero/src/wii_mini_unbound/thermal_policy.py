"""Fail-safe thermal policy and fan controller for TMP102 and 5V PWM fan."""

from dataclasses import dataclass
import math
from typing import Protocol


@dataclass(frozen=True)
class ThermalConfig:
    temp_min_c: float = 35.0
    temp_max_c: float = 65.0
    min_pwm_pct: int = 25
    max_pwm_pct: int = 100
    overheat_c: float = 75.0
    min_valid_temp_c: float = -20.0
    max_valid_temp_c: float = 120.0
    min_running_rpm: int = 500

    def __post_init__(self) -> None:
        for name in (
            "temp_min_c",
            "temp_max_c",
            "overheat_c",
            "min_valid_temp_c",
            "max_valid_temp_c",
        ):
            value = getattr(self, name)
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.min_valid_temp_c >= self.max_valid_temp_c:
            raise ValueError("min_valid_temp_c must be less than max_valid_temp_c")
        if not (self.min_valid_temp_c <= self.temp_min_c < self.temp_max_c <= self.max_valid_temp_c):
            raise ValueError("temp_min_c and temp_max_c must be ordered within valid bounds")
        if self.overheat_c < self.temp_max_c or self.overheat_c > self.max_valid_temp_c:
            raise ValueError("overheat_c must be between temp_max_c and max_valid_temp_c")
        if not (0 <= self.min_pwm_pct <= self.max_pwm_pct <= 100):
            raise ValueError("PWM bounds must satisfy 0 <= min_pwm_pct <= max_pwm_pct <= 100")
        if self.min_running_rpm < 0:
            raise ValueError("min_running_rpm must be non-negative")


@dataclass(frozen=True)
class ThermalSignals:
    temp_c: float | None
    rpm: int | None
    fresh: bool | None


@dataclass(frozen=True)
class FanCommand:
    pwm_pct: int
    fault: bool
    overheat: bool
    reason: str


def compute_fan_command(signals: ThermalSignals, config: ThermalConfig | None = None) -> FanCommand:
    cfg = config or ThermalConfig()

    if signals.fresh is not True:
        return FanCommand(100, True, False, "Thermal sensor snapshot is not confirmed fresh")

    if signals.temp_c is None or not math.isfinite(signals.temp_c):
        return FanCommand(100, True, False, "Temperature reading is missing or non-finite")

    if signals.temp_c < cfg.min_valid_temp_c or signals.temp_c > cfg.max_valid_temp_c:
        return FanCommand(100, True, False, "Temperature reading is outside valid sensor bounds")

    overheat = signals.temp_c >= cfg.overheat_c
    if overheat:
        pwm_pct = 100
    elif signals.temp_c <= cfg.temp_min_c:
        pwm_pct = cfg.min_pwm_pct
    elif signals.temp_c >= cfg.temp_max_c:
        pwm_pct = cfg.max_pwm_pct
    else:
        ratio = (signals.temp_c - cfg.temp_min_c) / (cfg.temp_max_c - cfg.temp_min_c)
        pwm_pct = round(cfg.min_pwm_pct + ratio * (cfg.max_pwm_pct - cfg.min_pwm_pct))
        pwm_pct = max(cfg.min_pwm_pct, min(cfg.max_pwm_pct, pwm_pct))

    if signals.rpm is not None:
        if signals.rpm < 0:
            return FanCommand(100, True, overheat, "Fan tachometer reading is negative")
        if pwm_pct > 0 and signals.rpm < cfg.min_running_rpm:
            return FanCommand(100, True, overheat, "Fan stall or low RPM fault detected")

    if overheat:
        return FanCommand(100, False, True, "Overheat threshold reached; forcing full speed")

    return FanCommand(pwm_pct, False, False, "Normal thermal control")


class ThermalHardwareAdapter(Protocol):
    def read_signals(self) -> ThermalSignals: ...

    def set_fan_pwm(self, pwm_pct: int) -> None: ...


class ThermalController:
    def __init__(self, hardware: ThermalHardwareAdapter, config: ThermalConfig | None = None) -> None:
        self._hardware = hardware
        self._config = config or ThermalConfig()

    def step(self) -> FanCommand:
        signals = self._hardware.read_signals()
        command = compute_fan_command(signals, self._config)
        self._hardware.set_fan_pwm(command.pwm_pct)
        return command
