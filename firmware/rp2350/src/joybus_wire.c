#include "joybus_wire.h"

static void set_stream_bit(uint32_t words[WII_JOYBUS_TX_WORD_COUNT], size_t index,
                           uint8_t value) {
    size_t word_index;
    uint32_t bit_index;
    if (index < 24u) {
        word_index = 0u;
        bit_index = (uint32_t)(23u - index);
    } else {
        const size_t data_index = index - 24u;
        word_index = 1u + data_index / 32u;
        bit_index = (uint32_t)(31u - data_index % 32u);
    }
    words[word_index] |= (uint32_t)value << bit_index;
}

bool wii_joybus_pack_response(
    const uint8_t *response,
    size_t response_length,
    uint32_t words[WII_JOYBUS_TX_WORD_COUNT],
    size_t *word_count
) {
    if (word_count != NULL) {
        *word_count = 0u;
    }
    if (response == NULL || words == NULL || word_count == NULL ||
        response_length == 0u ||
        response_length > WII_JOYBUS_MAX_RESPONSE_BYTES) {
        return false;
    }

    for (size_t index = 0; index < WII_JOYBUS_TX_WORD_COUNT; ++index) {
        words[index] = 0u;
    }

    /* Joybus framing: N x 8 data bits (MSB first) followed by a single
     * stop bit "1". There is no per-byte framing bit. */
    const size_t bit_count = response_length * 8u + 1u;
    const size_t remaining = bit_count > 24u ? bit_count - 24u : 0u;
    *word_count = 1u + (remaining + 31u) / 32u;
    words[0] = (uint32_t)(bit_count - 1u) << 24u;

    size_t stream_index = 0u;
    for (size_t byte_index = 0; byte_index < response_length; ++byte_index) {
        for (int bit = 7; bit >= 0; --bit) {
            set_stream_bit(
                words,
                stream_index++,
                (uint8_t)((response[byte_index] >> bit) & 1u)
            );
        }
    }
    set_stream_bit(words, stream_index, 1u);
    return true;
}
