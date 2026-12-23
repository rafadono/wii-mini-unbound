#include <assert.h>
#include <stdint.h>

#include "controller_protocol.h"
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

    uint8_t report[WII_JOYBUS_REPORT_SIZE];
    assert(wii_joybus_build_report(&state, false, report));
    assert(report[0] == 0xA0u);
    assert(report[1] == 0x81u);
    assert(report[2] == 0x00u);
    assert(report[3] == 0x00u);
    assert(report[4] == 0x7Bu);
    assert(report[5] == 0x6Fu);
    assert(report[6] == 0x30u);
    assert(report[7] == 0xFFu);
    assert(wii_joybus_build_report(&state, true, report));
    assert(report[0] == 0xA4u);
    state.connected = false;
    assert(wii_joybus_build_report(&state, false, report));
    assert(report[0] == 0u);
    assert(report[1] == 1u);
    assert(report[2] == 0x80u);
    assert(report[3] == 0x80u);
    assert(report[4] == 0x80u);
    assert(report[5] == 0x80u);
    assert(report[6] == 0u);
    assert(report[7] == 0u);
    state.connected = true;

    const uint8_t response[] = {0xA5u, 0x00u, 0xFFu};
    uint32_t tx_words[WII_JOYBUS_TX_WORD_COUNT];
    size_t tx_word_count = 0u;
    assert(wii_joybus_pack_response(
        response,
        sizeof(response),
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == 2u);
    assert((tx_words[0] >> 24u) == 26u);
    for (size_t index = 0; index < sizeof(response) * 9u; ++index) {
        const uint32_t actual = index < 24u
                                    ? (tx_words[0] >> (23u - index)) & 1u
                                    : (tx_words[1u + (index - 24u) / 32u] >>
                                       (31u - (index - 24u) % 32u)) &
                                          1u;
        const size_t bit_in_byte = index % 9u;
        const uint32_t expected = bit_in_byte == 8u
                                      ? (index + 1u == sizeof(response) * 9u)
                                      : ((response[index / 9u] >>
                                          (7u - bit_in_byte)) &
                                         1u);
        assert(actual == expected);
    }

    uint8_t maximum_response[WII_JOYBUS_MAX_RESPONSE_BYTES] = {0};
    assert(wii_joybus_pack_response(
        maximum_response,
        sizeof(maximum_response),
        tx_words,
        &tx_word_count
    ));
    assert(tx_word_count == WII_JOYBUS_TX_WORD_COUNT);
    assert((tx_words[0] >> 24u) == 89u);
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

    uint8_t bad_crc[WII_CONTROLLER_FRAME_SIZE];
    for (size_t index = 0; index < sizeof(frame); ++index) {
        bad_crc[index] = frame[index];
    }
    bad_crc[14] ^= 0x01u;
    assert(!wii_controller_decode_frame(bad_crc, sizeof(bad_crc), &state));
    assert(!wii_controller_decode_frame(frame, sizeof(frame) - 1u, &state));
    return 0;
}
