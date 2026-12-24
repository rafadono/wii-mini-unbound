#include <stdio.h>

#include "controller_protocol.h"
#include "hardware/gpio.h"
#include "hardware/spi.h"
#include "pico/stdlib.h"

#ifndef WII_SPI_RX_PIN
#define WII_SPI_RX_PIN 0
#endif
#ifndef WII_SPI_CSN_PIN
#define WII_SPI_CSN_PIN 1
#endif
#ifndef WII_SPI_SCK_PIN
#define WII_SPI_SCK_PIN 2
#endif
#ifndef WII_SPI_TX_PIN
#define WII_SPI_TX_PIN 3
#endif

#define SPI_FRAME_RATE_HZ 1000000u

static void configure_spi_slave(void) {
    spi_init(spi0, SPI_FRAME_RATE_HZ);
    /* Mode 3 matches the Pi bridge; see joybus_emulator.c for the reason. */
    spi_set_format(spi0, 8, SPI_CPOL_1, SPI_CPHA_1, SPI_MSB_FIRST);
    spi_set_slave(spi0, true);

    gpio_set_function(WII_SPI_RX_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_CSN_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_SCK_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_TX_PIN, GPIO_FUNC_SPI);
}

int main(void) {
    stdio_init_all();
    configure_spi_slave();

    uint8_t frame[WII_CONTROLLER_FRAME_SIZE];
    uint32_t invalid_frames = 0;
    uint32_t last_log_us = time_us_32();

    while (true) {
        wii_controller_state_t state;
        const int received = spi_read_blocking(spi0, 0, frame, sizeof(frame));
        if (received == (int)sizeof(frame) &&
            wii_controller_decode_frame(frame, sizeof(frame), &state)) {
            const uint32_t now_us = time_us_32();
            if ((uint32_t)(now_us - last_log_us) >= 250000u) {
                printf(
                    "port=%u connected=%u seq=%u buttons=%04x axes=%d,%d,%d,%d triggers=%u,%u invalid=%lu\n",
                    state.port,
                    state.connected ? 1u : 0u,
                    state.sequence,
                    state.buttons,
                    state.left_x,
                    state.left_y,
                    state.right_x,
                    state.right_y,
                    state.left_trigger,
                    state.right_trigger,
                    (unsigned long)invalid_frames
                );
                last_log_us = now_us;
                invalid_frames = 0;
            }
        } else {
            ++invalid_frames;
        }
    }
}
