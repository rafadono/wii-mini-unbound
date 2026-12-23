#ifndef WII_MINI_UNBOUND_JOYBUS_REPORT_H
#define WII_MINI_UNBOUND_JOYBUS_REPORT_H

#include <stdint.h>

#include "controller_protocol.h"

#define WII_JOYBUS_REPORT_SIZE 8u

bool wii_joybus_build_report(
    const wii_controller_state_t *state,
    bool origin,
    uint8_t report[WII_JOYBUS_REPORT_SIZE]
);

#endif
