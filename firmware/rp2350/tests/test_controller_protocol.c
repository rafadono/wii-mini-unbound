#include <assert.h>
#include <stdbool.h>
#include <stdint.h>

#include "controller_protocol.h"
#include "joybus_command.h"
#include "joybus_report.h"
#include "joybus_wire.h"

static uint16_t test_crc16_ccitt(const uint8_t *data, size_t length) {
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

static void set_test_crc(uint8_t frame[WII_CONTROLLER_FRAME_SIZE]) {
    const uint16_t crc =
        test_crc16_ccitt(frame, WII_CONTROLLER_FRAME_SIZE - 2u);
    frame[WII_CONTROLLER_FRAME_SIZE - 2u] = (uint8_t)crc;
    frame[WII_CONTROLLER_FRAME_SIZE - 1u] = (uint8_t)(crc >> 8u);
}

int main(void) {
    const uint8_t frame[WII_CONTROLLER_FRAME_SIZE] = {
        0x57, 0x55, 0x01, 0x1C, 0x34, 0x12, 0x78, 0x56,
        0x34, 0x12, 0x01, 0x01, 0x05, 0x40, 0x00, 0x80,
        0xFF, 0x7F, 0x2E, 0xFB, 0xE1, 0x10, 0x39, 0x30,
        0xFF, 0xFF, 0xFE, 0x67
    };
    wii_controller_state_t state;

    assert(wii_controller_decode_frame(frame, sizeof(frame), &state));
    assert(state.sequence == 0x1234u);
    assert(state.timestamp_us == 0x12345678u);
    assert(state.port == 1u);
    assert(state.connected);
    assert(state.buttons == 0x4005u);
    assert(state.left_x == INT16_MIN);
    assert(state.left_y == INT16_MAX);
    assert(state.right_x == -1234);
    assert(state.right_y == 4321);
    assert(state.left_trigger == 12345u);
    assert(state.right_trigger == UINT16_MAX);

    uint8_t fourth_port_frame[WII_CONTROLLER_FRAME_SIZE];
    for (size_t index = 0; index < sizeof(frame); ++index) {
        fourth_port_frame[index] = frame[index];
    }
    fourth_port_frame[10] = 3u;
    set_test_crc(fourth_port_frame);
    assert(wii_controller_decode_frame(
        fourth_port_frame,
        sizeof(fourth_port_frame),
        &state
    ));
    assert(state.port == 3u);
    fourth_port_frame[10] = WII_CONTROLLER_PORT_COUNT;
    set_test_crc(fourth_port_frame);
    assert(!wii_controller_decode_frame(
        fourth_port_frame,
        sizeof(fourth_port_frame),
        &state
    ));

    /* Expected values follow the GameCube poll report layout used by libogc
     * (PAD_BUTTON_*), MSB first:
     *   byte 0: 0 0 Origin Start Y X B A
     *   byte 1: 1 L R Z Up Down Right Left
     * buttons 0x4005 = A | X | DPAD_LEFT. */
    uint8_t report[WII_JOYBUS_REPORT_SIZE];
    assert(wii_joybus_build_report(&state, false, report));
    assert(report[0] == 0x05u);
    assert(report[1] == 0x81u);
    assert(report[2] == 0x00u);
    assert(report[3] == 0x00u);
    assert(report[4] == 0x7Bu);
    assert(report[5] == 0x6Fu);
    assert(report[6] == 0x30u);
    assert(report[7] == 0xFFu);
    assert(wii_joybus_build_report(&state, true, report));
    assert(report[0] == 0x25u);

    wii_controller_state_t buttons_state = state;
    buttons_state.buttons = WII_BUTTON_B | WII_BUTTON_Y | WII_BUTTON_START;
    assert(wii_joybus_build_report(&buttons_state, false, report));
    assert(report[0] == 0x1Au);
    assert(report[1] == 0x80u);
    buttons_state.buttons = WII_BUTTON_LEFT_SHOULDER |
                            WII_BUTTON_RIGHT_SHOULDER | WII_BUTTON_BACK |
                            WII_BUTTON_DPAD_UP | WII_BUTTON_DPAD_DOWN |
                            WII_BUTTON_DPAD_RIGHT;
    assert(wii_joybus_build_report(&buttons_state, false, report));
    assert(report[0] == 0x00u);
    assert(report[1] == 0xFEu);

    state.connected = false;
    assert(wii_joybus_build_report(&state, false, report));
    assert(report[0] == 0u);
    assert(report[1] == 0x80u);
    assert(report[2] == 0x80u);
    assert(report[3] == 0x80u);
    assert(report[4] == 0x80u);
    assert(report[5] == 0x80u);
    assert(report[6] == 0u);
    assert(report[7] == 0u);
    state.connected = true;

    /* Wire format: N x 8 data bits MSB first, then a single stop bit "1".
     * The first word carries (bit count - 1) in bits 31..24. */
    const uint8_t response[] = {0xA5u, 0x00u, 0xFFu};
    const uint8_t expected_bits[25] = {
        1, 0, 1, 0, 0, 1, 0, 1,
        0, 0, 0, 0, 0, 0, 0, 0,
        1, 1, 1, 1, 1, 1, 1, 1,
        1
    };
    uint32_t tx_words[WII_JOYBUS_TX_WORD_COUNT];
    size_t tx_word_count = 0u;
    assert(wii_joybus_pack_response(
        response,
        sizeof(response),
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == 2u);
    assert((tx_words[0] >> 24u) == 24u);
    assert((tx_words[0] & 0x00FFFFFFu) == 0xA500FFu);
    for (size_t index = 0; index < sizeof(expected_bits); ++index) {
        const uint32_t actual = index < 24u
                                    ? (tx_words[0] >> (23u - index)) & 1u
                                    : (tx_words[1u + (index - 24u) / 32u] >>
                                       (31u - (index - 24u) % 32u)) &
                                          1u;
        assert(actual == expected_bits[index]);
    }
    assert(tx_words[1] == 0x80000000u);

    uint8_t maximum_response[WII_JOYBUS_MAX_RESPONSE_BYTES] = {0};
    assert(wii_joybus_pack_response(
        maximum_response,
        sizeof(maximum_response),
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == WII_JOYBUS_TX_WORD_COUNT);
    assert((tx_words[0] >> 24u) == 80u);
    /* 81 bits: 24 in word 0, 32 in word 1, stop bit is the 25th of word 2. */
    assert(tx_words[2] == (1u << 7u));
    assert(!wii_joybus_pack_response(
        response,
        0u,
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == 0u);
    assert(!wii_joybus_pack_response(
        NULL,
        sizeof(response),
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == 0u);

    /* Command handling. */
    uint8_t reply[WII_JOYBUS_MAX_RESPONSE_BYTES];
    bool origin_pending = true;
    const uint8_t probe[] = {JOYBUS_CMD_PROBE};
    assert(wii_joybus_handle_command(probe, 1u, &state, &origin_pending, reply) == 3u);
    assert(reply[0] == 0x09u && reply[1] == 0x00u);
    assert(origin_pending);

    const uint8_t poll[] = {JOYBUS_CMD_POLL, 0x03u, 0x00u};
    assert(wii_joybus_handle_command(poll, 3u, &state, &origin_pending, reply) == 8u);
    assert(reply[0] == 0x25u);

    const uint8_t origin[] = {JOYBUS_CMD_ORIGIN};
    assert(wii_joybus_handle_command(origin, 1u, &state, &origin_pending, reply) == 10u);
    assert(!origin_pending);
    assert(reply[0] == 0x00u && reply[1] == 0x80u);
    for (size_t index = 2u; index < 6u; ++index) {
        assert(reply[index] == 0x80u);
    }
    assert(reply[6] == 0u && reply[7] == 0u && reply[8] == 0u && reply[9] == 0u);

    assert(wii_joybus_handle_command(poll, 3u, &state, &origin_pending, reply) == 8u);
    assert(reply[0] == 0x05u);

    const uint8_t reset[] = {JOYBUS_CMD_RESET};
    assert(wii_joybus_handle_command(reset, 1u, &state, &origin_pending, reply) == 3u);
    assert(origin_pending);

    const uint8_t recalibrate[] = {JOYBUS_CMD_RECALIBRATE, 0x00u, 0x00u};
    assert(wii_joybus_handle_command(recalibrate, 3u, &state, &origin_pending, reply) == 10u);
    assert(!origin_pending);

    const uint8_t truncated_poll[] = {JOYBUS_CMD_POLL, 0x03u};
    assert(wii_joybus_handle_command(truncated_poll, 2u, &state, &origin_pending, reply) == 0u);
    const uint8_t other_mode_poll[] = {JOYBUS_CMD_POLL, 0x00u, 0x00u};
    assert(wii_joybus_handle_command(other_mode_poll, 3u, &state, &origin_pending, reply) == 0u);
    const uint8_t unknown[] = {0x14u};
    assert(wii_joybus_handle_command(unknown, 1u, &state, &origin_pending, reply) == 0u);
    assert(wii_joybus_handle_command(poll, 0u, &state, &origin_pending, reply) == 0u);
    assert(wii_joybus_handle_command(poll, 4u, &state, &origin_pending, reply) == 0u);

    uint8_t bad_crc[WII_CONTROLLER_FRAME_SIZE];
    for (size_t index = 0; index < sizeof(frame); ++index) {
        bad_crc[index] = frame[index];
    }
    bad_crc[14] ^= 0x01u;
    assert(!wii_controller_decode_frame(bad_crc, sizeof(bad_crc), &state));
    assert(!wii_controller_decode_frame(frame, sizeof(frame) - 1u, &state));
    return 0;
}
