#ifndef WII_MINI_UNBOUND_JOYBUS_COMMAND_H
#define WII_MINI_UNBOUND_JOYBUS_COMMAND_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "controller_protocol.h"
#include "joybus_wire.h"

#define JOYBUS_CMD_PROBE 0x00u
#define JOYBUS_CMD_POLL 0x40u
#define JOYBUS_CMD_ORIGIN 0x41u
#define JOYBUS_CMD_RECALIBRATE 0x42u
#define JOYBUS_CMD_RESET 0xFFu
#define JOYBUS_MAX_COMMAND_BYTES 3u

/* Builds the controller's reply to one complete console command.
 * Returns the reply length in bytes, or 0 when the command is unsupported
 * and the line must stay silent. *origin_pending is per-port state: it is
 * set by reset, cleared by an origin/recalibrate request, and reported in
 * every poll reply. */
size_t wii_joybus_handle_command(
    const uint8_t *command,
    size_t command_length,
    const wii_controller_state_t *state,
    bool *origin_pending,
    uint8_t response[WII_JOYBUS_MAX_RESPONSE_BYTES]
);

#endif
