#ifndef WII_MINI_UNBOUND_CONTROLLER_PROTOCOL_H
#define WII_MINI_UNBOUND_CONTROLLER_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define WII_CONTROLLER_FRAME_SIZE 28u
#define WII_CONTROLLER_PROTOCOL_VERSION 1u
#define WII_CONTROLLER_PORT_COUNT 4u

typedef enum {
    WII_BUTTON_A = 1u << 0u,
    WII_BUTTON_B = 1u << 1u,
    WII_BUTTON_X = 1u << 2u,
    WII_BUTTON_Y = 1u << 3u,
    WII_BUTTON_START = 1u << 4u,
    WII_BUTTON_BACK = 1u << 5u,
    WII_BUTTON_GUIDE = 1u << 6u,
    WII_BUTTON_LEFT_SHOULDER = 1u << 7u,
    WII_BUTTON_RIGHT_SHOULDER = 1u << 8u,
    WII_BUTTON_LEFT_STICK = 1u << 9u,
    WII_BUTTON_RIGHT_STICK = 1u << 10u,
    WII_BUTTON_DPAD_UP = 1u << 11u,
    WII_BUTTON_DPAD_RIGHT = 1u << 12u,
    WII_BUTTON_DPAD_DOWN = 1u << 13u,
    WII_BUTTON_DPAD_LEFT = 1u << 14u
} wii_controller_button_t;

typedef struct {
    uint16_t sequence;
    uint32_t timestamp_us;
    uint8_t port;
    bool connected;
    uint16_t buttons;
    int16_t left_x;
    int16_t left_y;
    int16_t right_x;
    int16_t right_y;
    uint16_t left_trigger;
    uint16_t right_trigger;
} wii_controller_state_t;

bool wii_controller_decode_frame(
    const uint8_t *frame,
    size_t frame_size,
    wii_controller_state_t *state
);

#endif
