#ifndef WII_MINI_UNBOUND_JOYBUS_WIRE_H
#define WII_MINI_UNBOUND_JOYBUS_WIRE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define WII_JOYBUS_MAX_RESPONSE_BYTES 10u
/* 10 bytes x 8 bits + 1 stop bit = 81 bits: 24 in the first word, then 57. */
#define WII_JOYBUS_TX_WORD_COUNT 3u

bool wii_joybus_pack_response(
    const uint8_t *response,
    size_t response_length,
    uint32_t words[WII_JOYBUS_TX_WORD_COUNT],
    size_t *word_count
);

#endif
