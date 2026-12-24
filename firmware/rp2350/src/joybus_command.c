#include "joybus_command.h"

#include "joybus_report.h"

size_t wii_joybus_handle_command(
    const uint8_t *command,
    size_t command_length,
    const wii_controller_state_t *state,
    bool *origin_pending,
    uint8_t response[WII_JOYBUS_MAX_RESPONSE_BYTES]
) {
    if (command == NULL || state == NULL || origin_pending == NULL ||
        response == NULL || command_length == 0u ||
        command_length > JOYBUS_MAX_COMMAND_BYTES) {
        return 0u;
    }

    if (command_length == 1u &&
        (command[0] == JOYBUS_CMD_PROBE || command[0] == JOYBUS_CMD_RESET)) {
        /* Standard controller ID. Verify the status byte against a capture
         * from a real controller. */
        response[0] = 0x09u;
        response[1] = 0x00u;
        response[2] = 0x03u;
        if (command[0] == JOYBUS_CMD_RESET) {
            *origin_pending = true;
        }
        return 3u;
    }

    if ((command_length == 1u && command[0] == JOYBUS_CMD_ORIGIN) ||
        (command_length == 3u && command[0] == JOYBUS_CMD_RECALIBRATE)) {
        /* A centred origin, so that a stick held during probing does not
         * become the console's calibration point. */
        const wii_controller_state_t neutral = {0};
        if (!wii_joybus_build_report(&neutral, false, response)) {
            return 0u;
        }
        response[8] = 0u;
        response[9] = 0u;
        *origin_pending = false;
        return 10u;
    }

    if (command_length == 3u && command[0] == JOYBUS_CMD_POLL &&
        command[1] == 0x03u) {
        if (!wii_joybus_build_report(state, *origin_pending, response)) {
            return 0u;
        }
        return WII_JOYBUS_REPORT_SIZE;
    }

    return 0u;
}
