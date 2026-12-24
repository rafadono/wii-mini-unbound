"""Poll normalized Bluetooth gamepads and send fixed-size frames over SPI."""

from __future__ import annotations

import argparse
import logging
import time
from dataclasses import replace
from typing import Callable, Mapping, Protocol

from .controller_protocol import (
    CONTROLLER_PORT_COUNT,
    FRAME_SIZE,
    GamepadState,
    encode_frame,
)

LOGGER = logging.getLogger(__name__)


class ControllerSource(Protocol):
    def read(self) -> Mapping[int, GamepadState]: ...


class FrameTransport(Protocol):
    def send(self, frame: bytes) -> None: ...


class SpidevTransport:
    def __init__(
        self,
        bus: int = 0,
        device: int = 0,
        speed_hz: int = 1_000_000,
    ) -> None:
        try:
            import spidev
        except ImportError as error:
            raise RuntimeError(
                "spidev is required; install the software/pi-zero project"
            ) from error
        if bus < 0 or device < 0 or speed_hz <= 0:
            raise ValueError("SPI bus/device must be non-negative and speed must be positive")
        self._spi = spidev.SpiDev()
        self._spi.open(bus, device)
        # Mode 3: the RP2350 (PL022) slave needs CS toggled between bytes in
        # mode 0, while spidev keeps CS asserted for the whole frame.
        self._spi.mode = 3
        self._spi.bits_per_word = 8
        self._spi.max_speed_hz = speed_hz

    def send(self, frame: bytes) -> None:
        if len(frame) != FRAME_SIZE:
            raise ValueError(f"SPI frame must be exactly {FRAME_SIZE} bytes")
        self._spi.xfer2(list(frame))

    def close(self) -> None:
        self._spi.close()

    def __enter__(self) -> SpidevTransport:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class ControllerBridge:
    def __init__(
        self,
        source: ControllerSource,
        transport: FrameTransport,
        rate_hz: int = 250,
        clock_ns: Callable[[], int] = time.monotonic_ns,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not 1 <= rate_hz <= 1000:
            raise ValueError("rate_hz must be between 1 and 1000")
        self._source = source
        self._transport = transport
        self._period = 1 / rate_hz
        self._clock_ns = clock_ns
        self._sleep = sleep
        self._sequence = 0

    def send_latest_state(self) -> None:
        states = self._source.read()
        timestamp_us = (self._clock_ns() // 1000) & 0xFFFFFFFF
        for port in range(CONTROLLER_PORT_COUNT):
            state = states.get(port, GamepadState(port=port))
            frame_state = replace(
                state,
                sequence=self._sequence,
                timestamp_us=timestamp_us,
                port=port,
            )
            self._transport.send(encode_frame(frame_state))
            self._sequence = (self._sequence + 1) & 0xFFFF

    def run(self) -> None:
        deadline = time.monotonic()
        while True:
            self.send_latest_state()
            deadline += self._period
            remaining = deadline - time.monotonic()
            if remaining > 0:
                self._sleep(remaining)
            else:
                LOGGER.warning("Controller bridge missed its polling interval")
                deadline = time.monotonic()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping-database")
    parser.add_argument("--spi-bus", type=int, default=0)
    parser.add_argument("--spi-device", type=int, default=0)
    parser.add_argument("--spi-speed-hz", type=int, default=1_000_000)
    parser.add_argument("--rate-hz", type=int, default=250)
    arguments = parser.parse_args()

    from .controller_input import SdlGameControllerSource

    try:
        with SdlGameControllerSource(arguments.mapping_database) as source:
            with SpidevTransport(
                arguments.spi_bus,
                arguments.spi_device,
                arguments.spi_speed_hz,
            ) as transport:
                ControllerBridge(source, transport, rate_hz=arguments.rate_hz).run()
    except KeyboardInterrupt:
        LOGGER.info("Controller bridge stopped")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    raise SystemExit(main())
