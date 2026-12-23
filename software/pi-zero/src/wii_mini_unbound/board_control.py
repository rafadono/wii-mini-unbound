"""Fail-closed remote power and reset control with bounded optocoupler pulses."""

from dataclasses import dataclass
from typing import Callable, Protocol

from .storage_policy import Decision, StorageSignals, authorize_wii_power_on


@dataclass(frozen=True)
class BoardControlConfig:
    power_pulse_ms: int = 250
    reset_pulse_ms: int = 200
    min_pulse_ms: int = 50
    max_pulse_ms: int = 1000
    cooldown_s: float = 2.0

    def __post_init__(self) -> None:
        if self.min_pulse_ms <= 0 or self.max_pulse_ms < self.min_pulse_ms:
            raise ValueError("Pulse limits must satisfy 0 < min_pulse_ms <= max_pulse_ms")
        if not (self.min_pulse_ms <= self.power_pulse_ms <= self.max_pulse_ms):
            raise ValueError("power_pulse_ms is outside allowed bounds")
        if not (self.min_pulse_ms <= self.reset_pulse_ms <= self.max_pulse_ms):
            raise ValueError("reset_pulse_ms is outside allowed bounds")
        if self.cooldown_s < 0:
            raise ValueError("cooldown_s must be non-negative")


class BoardControlError(RuntimeError):
    pass


class PowerControlAdapter(Protocol):
    def read_signals(self) -> StorageSignals: ...

    def pulse_power(self, duration_ms: int) -> None: ...

    def pulse_reset(self, duration_ms: int) -> None: ...


def authorize_wii_power_off(signals: StorageSignals) -> Decision:
    if signals.fresh is not True:
        return Decision(False, "Hardware signal snapshot is not confirmed fresh")
    if signals.wii_off is not False:
        return Decision(False, "Wii-on state is not confirmed")
    return Decision(True, "Safe to request Wii power-off")


def authorize_wii_reset(signals: StorageSignals) -> Decision:
    if signals.fresh is not True:
        return Decision(False, "Hardware signal snapshot is not confirmed fresh")
    if signals.wii_off is not False:
        return Decision(False, "Wii-on state is not confirmed")
    if signals.drive_mounted is not False:
        return Decision(False, "Drive must be confirmed unmounted before resetting the Wii")
    return Decision(True, "Safe to request Wii reset")


class BoardController:
    def __init__(
        self,
        adapter: PowerControlAdapter,
        config: BoardControlConfig | None = None,
        monotonic: Callable[[], float] | None = None,
    ) -> None:
        self._adapter = adapter
        self._config = config or BoardControlConfig()
        self._monotonic = monotonic or _default_monotonic
        self._last_action_s: float | None = None

    def power_on(self) -> None:
        self._check_cooldown()
        self._require(authorize_wii_power_on(self._adapter.read_signals()))
        self._adapter.pulse_power(self._config.power_pulse_ms)
        self._last_action_s = self._monotonic()

    def power_off(self) -> None:
        self._check_cooldown()
        self._require(authorize_wii_power_off(self._adapter.read_signals()))
        self._adapter.pulse_power(self._config.power_pulse_ms)
        self._last_action_s = self._monotonic()

    def reset(self) -> None:
        self._check_cooldown()
        self._require(authorize_wii_reset(self._adapter.read_signals()))
        self._adapter.pulse_reset(self._config.reset_pulse_ms)
        self._last_action_s = self._monotonic()

    def _check_cooldown(self) -> None:
        if self._last_action_s is None:
            return
        elapsed = self._monotonic() - self._last_action_s
        if elapsed < self._config.cooldown_s:
            raise BoardControlError("Control action rejected during cooldown window")

    @staticmethod
    def _require(decision: Decision) -> None:
        if not decision.allowed:
            raise BoardControlError(decision.reason)


def _default_monotonic() -> float:
    import time

    return time.monotonic()
