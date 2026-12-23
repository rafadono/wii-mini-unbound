#include "controller_protocol.h"

#define WII_FRAME_MAGIC_0 ((uint8_t)'W')
#define WII_FRAME_MAGIC_1 ((uint8_t)'U')
#define WII_FRAME_CONNECTED_FLAG 0x01u

static uint16_t read_u16_le(const uint8_t *data) {
    return (uint16_t)data[0] | ((uint16_t)data[1] << 8u);
}

static uint32_t read_u32_le(const uint8_t *data) {
    return (uint32_t)data[0] |
           ((uint32_t)data[1] << 8u) |
           ((uint32_t)data[2] << 16u) |
           ((uint32_t)data[3] << 24u);
}

static int16_t read_i16_le(const uint8_t *data) {
    const uint16_t value = read_u16_le(data);
    if (value <= INT16_MAX) {
        return (int16_t)value;
    }
    return (int16_t)((int32_t)value - 0x10000);
}

static uint16_t crc16_ccitt(const uint8_t *data, size_t length) {
    uint16_t crc = 0xFFFFu;
    for (size_t index = 0; index < length; ++index) {
        crc ^= (uint16_t)data[index] << 8u;
        for (unsigned bit = 0; bit < 8u; ++bit) {
            crc = (crc & 0x8000u) != 0u
                      ? (uint16_t)((crc << 1u) ^ 0x1021u)
                      : (uint16_t)(crc << 1u);
        }
    }
    return crc;
}

bool wii_controller_decode_frame(
    const uint8_t *frame,
    size_t frame_size,
    wii_controller_state_t *state
) {
    if (frame == NULL || state == NULL || frame_size != WII_CONTROLLER_FRAME_SIZE) {
        return false;
    }
    if (frame[0] != WII_FRAME_MAGIC_0 ||
        frame[1] != WII_FRAME_MAGIC_1 ||
        frame[2] != WII_CONTROLLER_PROTOCOL_VERSION ||
        frame[3] != WII_CONTROLLER_FRAME_SIZE ||
        frame[10] >= WII_CONTROLLER_PORT_COUNT ||
        (frame[11] & (uint8_t)~WII_FRAME_CONNECTED_FLAG) != 0u) {
        return false;
    }
    if (crc16_ccitt(frame, WII_CONTROLLER_FRAME_SIZE - 2u) !=
        read_u16_le(&frame[WII_CONTROLLER_FRAME_SIZE - 2u])) {
        return false;
    }

    state->sequence = read_u16_le(&frame[4]);
    state->timestamp_us = read_u32_le(&frame[6]);
    state->port = frame[10];
    state->connected = (frame[11] & WII_FRAME_CONNECTED_FLAG) != 0u;
    state->buttons = read_u16_le(&frame[12]);
    state->left_x = read_i16_le(&frame[14]);
    state->left_y = read_i16_le(&frame[16]);
    state->right_x = read_i16_le(&frame[18]);
    state->right_y = read_i16_le(&frame[20]);
    state->left_trigger = read_u16_le(&frame[22]);
    state->right_trigger = read_u16_le(&frame[24]);
    return true;
}
