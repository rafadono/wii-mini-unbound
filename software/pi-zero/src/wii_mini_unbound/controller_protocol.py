"""Canonical gamepad state and versioned Pi-to-RP2350 SPI frames."""

from __future__ import annotations

import binascii
import struct
from dataclasses import dataclass
from enum import IntFlag

MAGIC = b"WU"
PROTOCOL_VERSION = 1
FRAME_SIZE = 28
CONNECTED_FLAG = 0x01
CONTROLLER_PORT_COUNT = 4
_PREFIX = struct.Struct("<2sBBHIBBHhhhhHH")


class Button(IntFlag):
    A = 1 << 0
    B = 1 << 1
    X = 1 << 2
    Y = 1 << 3
    START = 1 << 4
    BACK = 1 << 5
    GUIDE = 1 << 6
    LEFT_SHOULDER = 1 << 7
    RIGHT_SHOULDER = 1 << 8
    LEFT_STICK = 1 << 9
    RIGHT_STICK = 1 << 10
    DPAD_UP = 1 << 11
    DPAD_RIGHT = 1 << 12
    DPAD_DOWN = 1 << 13
    DPAD_LEFT = 1 << 14


@dataclass(frozen=True)
class GamepadState:
    sequence: int = 0
    timestamp_us: int = 0
    port: int = 0
    connected: bool = False
    buttons: int = 0
    left_x: int = 0
    left_y: int = 0
    right_x: int = 0
    right_y: int = 0
    left_trigger: int = 0
    right_trigger: int = 0

    def __post_init__(self) -> None:
        _require_range("sequence", self.sequence, 0, 0xFFFF)
        _require_range("timestamp_us", self.timestamp_us, 0, 0xFFFFFFFF)
        _require_range("port", self.port, 0, CONTROLLER_PORT_COUNT - 1)
        _require_range("buttons", self.buttons, 0, 0xFFFF)
        for field in ("left_x", "left_y", "right_x", "right_y"):
            _require_range(field, getattr(self, field), -0x8000, 0x7FFF)
        for field in ("left_trigger", "right_trigger"):
            _require_range(field, getattr(self, field), 0, 0xFFFF)
        if not isinstance(self.connected, bool):
            raise ValueError("connected must be a bool")


def _require_range(name: str, value: int, minimum: int, maximum: int) -> None:
    if not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer in [{minimum}, {maximum}]")


def normalize_axis(value: int) -> int:
    """Clamp an SDL signed stick axis to the wire format's signed 16-bit range."""
    return max(-0x8000, min(0x7FFF, int(value)))


def normalize_trigger(value: int) -> int:
    """Scale SDL's 0..32767 trigger range to the canonical unsigned 16-bit range."""
    clamped = max(0, min(0x7FFF, int(value)))
    return (clamped * 0xFFFF + 0x3FFF) // 0x7FFF


def crc16_ccitt(data: bytes) -> int:
    return binascii.crc_hqx(data, 0xFFFF)


def encode_frame(state: GamepadState) -> bytes:
    flags = CONNECTED_FLAG if state.connected else 0
    prefix = _PREFIX.pack(
        MAGIC,
        PROTOCOL_VERSION,
        FRAME_SIZE,
        state.sequence,
        state.timestamp_us,
        state.port,
        flags,
        state.buttons,
        state.left_x,
        state.left_y,
        state.right_x,
        state.right_y,
        state.left_trigger,
        state.right_trigger,
    )
    return prefix + struct.pack("<H", crc16_ccitt(prefix))


def decode_frame(frame: bytes) -> GamepadState:
    if len(frame) != FRAME_SIZE:
        raise ValueError(f"frame must be exactly {FRAME_SIZE} bytes")
    prefix, received_crc = frame[:-2], struct.unpack_from("<H", frame, FRAME_SIZE - 2)[0]
    if crc16_ccitt(prefix) != received_crc:
        raise ValueError("frame CRC mismatch")

    (
        magic,
        version,
        declared_size,
        sequence,
        timestamp_us,
        port,
        flags,
        buttons,
        left_x,
        left_y,
        right_x,
        right_y,
        left_trigger,
        right_trigger,
    ) = _PREFIX.unpack(prefix)
    if magic != MAGIC:
        raise ValueError("invalid frame magic")
    if version != PROTOCOL_VERSION:
        raise ValueError(f"unsupported protocol version: {version}")
    if declared_size != FRAME_SIZE:
        raise ValueError(f"invalid declared frame size: {declared_size}")
    if flags & ~CONNECTED_FLAG:
        raise ValueError("reserved frame flags must be zero")

    return GamepadState(
        sequence=sequence,
        timestamp_us=timestamp_us,
        port=port,
        connected=bool(flags & CONNECTED_FLAG),
        buttons=buttons,
        left_x=left_x,
        left_y=left_y,
        right_x=right_x,
        right_y=right_y,
        left_trigger=left_trigger,
        right_trigger=right_trigger,
    )
