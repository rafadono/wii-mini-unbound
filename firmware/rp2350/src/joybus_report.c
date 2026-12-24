#include "joybus_report.h"

static bool button_pressed(const wii_controller_state_t *state, uint16_t button) {
    return state->connected && (state->buttons & button) != 0u;
}

static uint8_t axis_to_stick(int16_t value, bool invert) {
    int32_t normalized = (int32_t)value + 32768;
    if (invert) {
        normalized = 65536 - normalized;
        if (normalized > 65535) {
            normalized = 65535;
        }
    }
    return (uint8_t)((normalized * 255 + 32767) / 65535);
}

static uint8_t trigger_to_byte(uint16_t value) {
    return (uint8_t)(((uint32_t)value * 255u + 32767u) / 65535u);
}

bool wii_joybus_build_report(
    const wii_controller_state_t *state,
    bool origin,
    uint8_t report[WII_JOYBUS_REPORT_SIZE]
) {
    if (state == 0 || report == 0) {
        return false;
    }

    /* GameCube poll report, MSB first (libogc PAD_BUTTON_* layout):
     * byte 0: 0 0 Origin Start Y X B A
     * byte 1: 1 L R Z Up Down Right Left */
    report[0] =
        (uint8_t)((origin ? 1u : 0u) << 5u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_START) ? 1u : 0u) << 4u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_Y) ? 1u : 0u) << 3u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_X) ? 1u : 0u) << 2u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_B) ? 1u : 0u) << 1u) |
        (uint8_t)(button_pressed(state, WII_BUTTON_A) ? 1u : 0u);

    report[1] =
        0x80u |
        (uint8_t)((button_pressed(state, WII_BUTTON_LEFT_SHOULDER) ? 1u : 0u) << 6u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_RIGHT_SHOULDER) ? 1u : 0u) << 5u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_BACK) ? 1u : 0u) << 4u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_DPAD_UP) ? 1u : 0u) << 3u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_DPAD_DOWN) ? 1u : 0u) << 2u) |
        (uint8_t)((button_pressed(state, WII_BUTTON_DPAD_RIGHT) ? 1u : 0u) << 1u) |
        (uint8_t)(button_pressed(state, WII_BUTTON_DPAD_LEFT) ? 1u : 0u);

    report[2] = axis_to_stick(state->connected ? state->left_x : 0, false);
    report[3] = axis_to_stick(state->connected ? state->left_y : 0, true);
    report[4] = axis_to_stick(state->connected ? state->right_x : 0, false);
    report[5] = axis_to_stick(state->connected ? state->right_y : 0, true);
    report[6] = state->connected ? trigger_to_byte(state->left_trigger) : 0u;
    report[7] = state->connected ? trigger_to_byte(state->right_trigger) : 0u;
    return true;
}
