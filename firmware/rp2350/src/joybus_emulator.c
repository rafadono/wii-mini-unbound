#include <stdbool.h>
#include <stdint.h>

#include "controller_protocol.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/irq.h"
#include "hardware/pio.h"
#include "hardware/spi.h"
#include "hardware/sync.h"
#include "joybus.pio.h"
#include "joybus_report.h"
#include "joybus_wire.h"
#include "pico/stdlib.h"

#ifndef WII_SPI_RX_PIN
#define WII_SPI_RX_PIN 16
#endif
#ifndef WII_SPI_CSN_PIN
#define WII_SPI_CSN_PIN 17
#endif
#ifndef WII_SPI_SCK_PIN
#define WII_SPI_SCK_PIN 18
#endif
#ifndef WII_SPI_TX_PIN
#define WII_SPI_TX_PIN 19
#endif
#ifndef WII_JOYBUS_PORT0_PIN
#define WII_JOYBUS_PORT0_PIN 8
#endif
#ifndef WII_JOYBUS_PORT1_PIN
#define WII_JOYBUS_PORT1_PIN 9
#endif
#ifndef WII_JOYBUS_PORT2_PIN
#define WII_JOYBUS_PORT2_PIN 10
#endif
#ifndef WII_JOYBUS_PORT3_PIN
#define WII_JOYBUS_PORT3_PIN 11
#endif

#define SPI_FRAME_RATE_HZ 1000000u
#define JOYBUS_PIO_CLOCK_HZ 30000000u
#define CONTROLLER_STALE_US 50000u

static PIO joybus_pio = pio0;
static const uint joybus_pins[WII_CONTROLLER_PORT_COUNT] = {
    WII_JOYBUS_PORT0_PIN,
    WII_JOYBUS_PORT1_PIN,
    WII_JOYBUS_PORT2_PIN,
    WII_JOYBUS_PORT3_PIN,
};
static uint joybus_sms[WII_CONTROLLER_PORT_COUNT];
static uint joybus_program_offset;
static pio_sm_config joybus_configs[WII_CONTROLLER_PORT_COUNT];
static uint spi_dma_channels[2];
static uint8_t spi_frames[2][WII_CONTROLLER_FRAME_SIZE];
static wii_controller_state_t gamepad_states[WII_CONTROLLER_PORT_COUNT];
static uint32_t gamepad_updated_us[WII_CONTROLLER_PORT_COUNT];
static uint8_t command_bytes[WII_CONTROLLER_PORT_COUNT][3];
static uint8_t command_lengths[WII_CONTROLLER_PORT_COUNT];
static bool origin_pending[WII_CONTROLLER_PORT_COUNT] = {
    true, true, true, true
};

static void spi_dma_irq_handler(void) {
    const uint32_t pending = dma_hw->ints0;
    for (uint index = 0; index < 2u; ++index) {
        const uint channel = spi_dma_channels[index];
        const uint32_t mask = 1u << channel;
        if ((pending & mask) == 0u) {
            continue;
        }

        dma_hw->ints0 = mask;
        wii_controller_state_t decoded;
        if (wii_controller_decode_frame(
                spi_frames[index],
                sizeof(spi_frames[index]),
                &decoded
            )) {
            gamepad_states[decoded.port] = decoded;
            gamepad_updated_us[decoded.port] = time_us_32();
        }

        dma_channel_set_write_addr(channel, spi_frames[index], false);
        dma_channel_set_trans_count(
            channel,
            WII_CONTROLLER_FRAME_SIZE,
            false
        );
    }
}

static void configure_spi_receiver(void) {
    spi_init(spi0, SPI_FRAME_RATE_HZ);
    spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);
    spi_set_slave(spi0, true);
    gpio_set_function(WII_SPI_RX_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_CSN_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_SCK_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_TX_PIN, GPIO_FUNC_SPI);

    spi_dma_channels[0] = dma_claim_unused_channel(true);
    spi_dma_channels[1] = dma_claim_unused_channel(true);
    for (uint index = 0; index < 2u; ++index) {
        const uint channel = spi_dma_channels[index];
        const uint next = spi_dma_channels[1u - index];
        dma_channel_config config = dma_channel_get_default_config(channel);
        channel_config_set_transfer_data_size(&config, DMA_SIZE_8);
        channel_config_set_read_increment(&config, false);
        channel_config_set_write_increment(&config, true);
        channel_config_set_dreq(&config, DREQ_SPI0_RX);
        channel_config_set_chain_to(&config, next);
        dma_channel_configure(
            channel,
            &config,
            spi_frames[index],
            &spi_get_hw(spi0)->dr,
            WII_CONTROLLER_FRAME_SIZE,
            false
        );
        dma_channel_set_irq0_enabled(channel, true);
    }

    irq_set_exclusive_handler(DMA_IRQ_0, spi_dma_irq_handler);
    irq_set_enabled(DMA_IRQ_0, true);
    dma_channel_start(spi_dma_channels[0]);
}

static void configure_joybus(void) {
    joybus_program_offset = pio_add_program(joybus_pio, &joybus_program);
    for (uint port = 0; port < WII_CONTROLLER_PORT_COUNT; ++port) {
        const uint pin = joybus_pins[port];
        const uint sm = pio_claim_unused_sm(joybus_pio, true);
        joybus_sms[port] = sm;
        pio_sm_config *config = &joybus_configs[port];
        *config = joybus_program_get_default_config(joybus_program_offset);
        sm_config_set_in_pins(config, pin);
        sm_config_set_set_pins(config, pin, 1u);
        sm_config_set_sideset_pins(config, pin);
        sm_config_set_in_shift(config, false, true, 9u);
        sm_config_set_out_shift(config, false, true, 32u);
        sm_config_set_clkdiv(
            config,
            (float)clock_get_hz(clk_sys) / (float)JOYBUS_PIO_CLOCK_HZ
        );

        pio_gpio_init(joybus_pio, pin);
        gpio_pull_up(pin);
        pio_sm_set_consecutive_pindirs(joybus_pio, sm, pin, 1u, false);
        pio_sm_init(
            joybus_pio,
            sm,
            joybus_program_offset + joybus_offset_listen,
            config
        );
        pio_sm_set_enabled(joybus_pio, sm, true);
    }
}

static void send_joybus_response(
    uint port,
    const uint8_t *response,
    size_t response_length
) {
    if (port >= WII_CONTROLLER_PORT_COUNT) {
        return;
    }

    uint32_t words[WII_JOYBUS_TX_WORD_COUNT];
    size_t word_count;
    if (!wii_joybus_pack_response(
            response,
            response_length,
            words,
            &word_count
        )) {
        return;
    }

    const uint sm = joybus_sms[port];
    pio_sm_set_enabled(joybus_pio, sm, false);
    pio_sm_clear_fifos(joybus_pio, sm);
    pio_sm_init(
        joybus_pio,
        sm,
        joybus_program_offset + joybus_offset_transmit,
        &joybus_configs[port]
    );
    for (size_t index = 0; index < word_count; ++index) {
        pio_sm_put_blocking(joybus_pio, sm, words[index]);
    }
    pio_sm_set_enabled(joybus_pio, sm, true);
}

static wii_controller_state_t current_gamepad_state(uint8_t port) {
    const uint32_t interrupt_state = save_and_disable_interrupts();
    wii_controller_state_t state = gamepad_states[port];
    const uint32_t updated_us = gamepad_updated_us[port];
    restore_interrupts(interrupt_state);

    if ((uint32_t)(time_us_32() - updated_us) > CONTROLLER_STALE_US) {
        state.connected = false;
    }
    return state;
}

static void handle_joybus_command(
    uint8_t port,
    const uint8_t *command,
    uint8_t length
) {
    uint8_t response[MAX_JOYBUS_RESPONSE_BYTES];
    size_t response_length = 0u;

    if (length == 1u && (command[0] == 0x00u || command[0] == 0xFFu)) {
        response[0] = 0x09u;
        response[1] = 0x00u;
        response[2] = 0x03u;
        response_length = 3u;
    } else if ((command[0] == 0x41u || command[0] == 0x42u) &&
               (length == 1u || length == 3u)) {
        const wii_controller_state_t state = current_gamepad_state(port);
        if (!wii_joybus_build_report(&state, true, response)) {
            return;
        }
        response[8] = 0u;
        response[9] = 0u;
        response_length = 10u;
        origin_pending[port] = false;
    } else if (command[0] == 0x40u && length == 3u && command[1] == 0x03u) {
        const wii_controller_state_t state = current_gamepad_state(port);
        if (!wii_joybus_build_report(&state, origin_pending[port], response)) {
            return;
        }
        response_length = WII_JOYBUS_REPORT_SIZE;
    }

    if (response_length != 0u) {
        // The stop bit is sampled before its 4-us cell ends; retain a 4-us reply guard.
        busy_wait_us_32(6u);
        send_joybus_response(port, response, response_length);
    }
}

static void service_joybus_input(void) {
    for (uint port = 0; port < WII_CONTROLLER_PORT_COUNT; ++port) {
        const uint sm = joybus_sms[port];
        while (pio_sm_get_rx_fifo_level(joybus_pio, sm) > 0u) {
            const uint32_t encoded = pio_sm_get(joybus_pio, sm);
            if (command_lengths[port] >= sizeof(command_bytes[port])) {
                command_lengths[port] = 0u;
            }
            command_bytes[port][command_lengths[port]++] =
                (uint8_t)((encoded >> 1u) & 0xFFu);

            if ((encoded & 1u) != 0u) {
                handle_joybus_command(
                    (uint8_t)port,
                    command_bytes[port],
                    command_lengths[port]
                );
                command_lengths[port] = 0u;
            } else if (command_lengths[port] == sizeof(command_bytes[port])) {
                command_lengths[port] = 0u;
            }
        }
    }
}

int main(void) {
    configure_spi_receiver();
    configure_joybus();

    while (true) {
        service_joybus_input();
        tight_loop_contents();
    }
}
