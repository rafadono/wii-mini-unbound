"""SDL GameController input adapter for Bluetooth HID gamepads."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .controller_protocol import (
    CONTROLLER_PORT_COUNT,
    Button,
    GamepadState,
    normalize_axis,
    normalize_trigger,
)


_BUTTON_MAP = (
    ("SDL_CONTROLLER_BUTTON_A", Button.A),
    ("SDL_CONTROLLER_BUTTON_B", Button.B),
    ("SDL_CONTROLLER_BUTTON_X", Button.X),
    ("SDL_CONTROLLER_BUTTON_Y", Button.Y),
    ("SDL_CONTROLLER_BUTTON_START", Button.START),
    ("SDL_CONTROLLER_BUTTON_BACK", Button.BACK),
    ("SDL_CONTROLLER_BUTTON_GUIDE", Button.GUIDE),
    ("SDL_CONTROLLER_BUTTON_LEFTSHOULDER", Button.LEFT_SHOULDER),
    ("SDL_CONTROLLER_BUTTON_RIGHTSHOULDER", Button.RIGHT_SHOULDER),
    ("SDL_CONTROLLER_BUTTON_LEFTSTICK", Button.LEFT_STICK),
    ("SDL_CONTROLLER_BUTTON_RIGHTSTICK", Button.RIGHT_STICK),
    ("SDL_CONTROLLER_BUTTON_DPAD_UP", Button.DPAD_UP),
    ("SDL_CONTROLLER_BUTTON_DPAD_RIGHT", Button.DPAD_RIGHT),
    ("SDL_CONTROLLER_BUTTON_DPAD_DOWN", Button.DPAD_DOWN),
    ("SDL_CONTROLLER_BUTTON_DPAD_LEFT", Button.DPAD_LEFT),
)


class SdlGameControllerSource:
    """Read up to four mapped SDL controllers and assign them to ports 0 through 3."""

    def __init__(self, mapping_database: str | Path | None = None) -> None:
        try:
            import sdl2
        except ImportError as error:
            raise RuntimeError(
                "PySDL2 is required; install the software/pi-zero project"
            ) from error

        self._sdl: Any = sdl2
        self._controllers: dict[int, tuple[int, Any]] = {}
        self._closed = False
        flags = sdl2.SDL_INIT_GAMECONTROLLER | sdl2.SDL_INIT_JOYSTICK
        if sdl2.SDL_Init(flags) != 0:
            raise RuntimeError(f"SDL initialization failed: {self._error()}")

        if mapping_database is not None:
            path = os.fsencode(mapping_database)
            if sdl2.SDL_GameControllerAddMappingsFromFile(path) < 0:
                self.close()
                raise RuntimeError(f"Could not load controller mappings: {mapping_database}")

    def read(self) -> dict[int, GamepadState]:
        if self._closed:
            raise RuntimeError("Controller source is closed")
        self._sdl.SDL_PumpEvents()
        self._refresh_devices()
        self._sdl.SDL_GameControllerUpdate()

        states = {
            port: GamepadState(port=port) for port in range(CONTROLLER_PORT_COUNT)
        }
        for port, controller in self._controllers.values():
            states[port] = self._read_controller(port, controller)
        return states

    def close(self) -> None:
        if self._closed:
            return
        for _, controller in self._controllers.values():
            self._sdl.SDL_GameControllerClose(controller)
        self._controllers.clear()
        self._sdl.SDL_QuitSubSystem(
            self._sdl.SDL_INIT_GAMECONTROLLER | self._sdl.SDL_INIT_JOYSTICK
        )
        self._closed = True

    def _refresh_devices(self) -> None:
        current_instances = set()
        count = self._sdl.SDL_NumJoysticks()
        for index in range(count):
            if not self._sdl.SDL_IsGameController(index):
                continue
            instance = int(self._sdl.SDL_JoystickGetDeviceInstanceID(index))
            if instance < 0:
                continue
            current_instances.add(instance)
            if instance in self._controllers:
                continue

            used_ports = {port for port, _ in self._controllers.values()}
            free_ports = [
                port
                for port in range(CONTROLLER_PORT_COUNT)
                if port not in used_ports
            ]
            if not free_ports:
                continue
            controller = self._sdl.SDL_GameControllerOpen(index)
            if not controller:
                continue
            self._controllers[instance] = (free_ports[0], controller)

        for instance, (_, controller) in list(self._controllers.items()):
            if (
                instance not in current_instances
                or not self._sdl.SDL_GameControllerGetAttached(controller)
            ):
                self._sdl.SDL_GameControllerClose(controller)
                del self._controllers[instance]

    def _read_controller(self, port: int, controller: Any) -> GamepadState:
        buttons = 0
        for name, button in _BUTTON_MAP:
            if self._sdl.SDL_GameControllerGetButton(
                controller, getattr(self._sdl, name)
            ):
                buttons |= int(button)

        axis = self._sdl.SDL_GameControllerGetAxis
        return GamepadState(
            port=port,
            connected=True,
            buttons=buttons,
            left_x=normalize_axis(axis(controller, self._sdl.SDL_CONTROLLER_AXIS_LEFTX)),
            left_y=normalize_axis(axis(controller, self._sdl.SDL_CONTROLLER_AXIS_LEFTY)),
            right_x=normalize_axis(axis(controller, self._sdl.SDL_CONTROLLER_AXIS_RIGHTX)),
            right_y=normalize_axis(axis(controller, self._sdl.SDL_CONTROLLER_AXIS_RIGHTY)),
            left_trigger=normalize_trigger(
                axis(controller, self._sdl.SDL_CONTROLLER_AXIS_TRIGGERLEFT)
            ),
            right_trigger=normalize_trigger(
                axis(controller, self._sdl.SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
            ),
        )

    def _error(self) -> str:
        value = self._sdl.SDL_GetError()
        return value.decode("utf-8", errors="replace") if value else "unknown SDL error"

    def __enter__(self) -> SdlGameControllerSource:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
