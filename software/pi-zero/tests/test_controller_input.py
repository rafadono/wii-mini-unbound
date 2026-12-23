import sys
import types
import unittest
from unittest.mock import patch
from pathlib import Path

software_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(software_root / "src"))
from wii_mini_unbound.controller_input import SdlGameControllerSource  # noqa: E402
from wii_mini_unbound.controller_protocol import Button  # noqa: E402


class FakeSdl:
    SDL_INIT_GAMECONTROLLER = 1
    SDL_INIT_JOYSTICK = 2
    SDL_CONTROLLER_BUTTON_A = 0
    SDL_CONTROLLER_BUTTON_B = 1
    SDL_CONTROLLER_BUTTON_X = 2
    SDL_CONTROLLER_BUTTON_Y = 3
    SDL_CONTROLLER_BUTTON_START = 4
    SDL_CONTROLLER_BUTTON_BACK = 5
    SDL_CONTROLLER_BUTTON_GUIDE = 6
    SDL_CONTROLLER_BUTTON_LEFTSHOULDER = 7
    SDL_CONTROLLER_BUTTON_RIGHTSHOULDER = 8
    SDL_CONTROLLER_BUTTON_LEFTSTICK = 9
    SDL_CONTROLLER_BUTTON_RIGHTSTICK = 10
    SDL_CONTROLLER_BUTTON_DPAD_UP = 11
    SDL_CONTROLLER_BUTTON_DPAD_RIGHT = 12
    SDL_CONTROLLER_BUTTON_DPAD_DOWN = 13
    SDL_CONTROLLER_BUTTON_DPAD_LEFT = 14
    SDL_CONTROLLER_AXIS_LEFTX = 0
    SDL_CONTROLLER_AXIS_LEFTY = 1
    SDL_CONTROLLER_AXIS_RIGHTX = 2
    SDL_CONTROLLER_AXIS_RIGHTY = 3
    SDL_CONTROLLER_AXIS_TRIGGERLEFT = 4
    SDL_CONTROLLER_AXIS_TRIGGERRIGHT = 5

    def __init__(self):
        self.closed = []

    def SDL_Init(self, _flags):
        return 0

    def SDL_NumJoysticks(self):
        return 4

    def SDL_IsGameController(self, _index):
        return True

    def SDL_JoystickGetDeviceInstanceID(self, index):
        return 100 + index

    def SDL_GameControllerOpen(self, index):
        return {"index": index}

    def SDL_GameControllerGetAttached(self, _controller):
        return True

    def SDL_GameControllerGetButton(self, controller, button):
        return int(controller["index"] == 0 and button == self.SDL_CONTROLLER_BUTTON_A)

    def SDL_GameControllerGetAxis(self, controller, axis):
        values = {
            self.SDL_CONTROLLER_AXIS_LEFTX: -32768,
            self.SDL_CONTROLLER_AXIS_LEFTY: 32767,
            self.SDL_CONTROLLER_AXIS_RIGHTX: 0,
            self.SDL_CONTROLLER_AXIS_RIGHTY: 0,
            self.SDL_CONTROLLER_AXIS_TRIGGERLEFT: 32767,
            self.SDL_CONTROLLER_AXIS_TRIGGERRIGHT: 0,
        }
        return values[axis] if controller["index"] == 0 else 0

    def SDL_PumpEvents(self):
        pass

    def SDL_GameControllerUpdate(self):
        pass

    def SDL_GameControllerClose(self, controller):
        self.closed.append(controller)

    def SDL_QuitSubSystem(self, _flags):
        pass

    def SDL_GameControllerAddMappingsFromFile(self, _path):
        return 1


class ControllerInputTests(unittest.TestCase):
    def test_sdl_mapping_normalizes_four_devices_to_gamepad_ports(self):
        fake_sdl = FakeSdl()
        fake_module = types.ModuleType("sdl2")
        for name in dir(fake_sdl):
            if name.startswith("SDL_"):
                setattr(fake_module, name, getattr(fake_sdl, name))
        with patch.dict(sys.modules, {"sdl2": fake_module}):
            source = SdlGameControllerSource()
            states = source.read()
            source.close()

        self.assertEqual(set(states), {0, 1, 2, 3})
        self.assertTrue(all(state.connected for state in states.values()))
        self.assertEqual(states[0].buttons, int(Button.A))
        self.assertEqual(states[0].left_x, -32768)
        self.assertEqual(states[0].left_trigger, 65535)
        self.assertEqual(states[1].buttons, 0)
        self.assertEqual(states[2].port, 2)
        self.assertEqual(states[3].port, 3)


if __name__ == "__main__":
    unittest.main()
