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
#include "joybus_command.h"
#include "joybus_report.h"
#include "joybus_wire.h"
#include "pico/stdlib.h"

/* Pico 2 bench defaults. SPI0 sits on GPIO0-3 so that it does not overlap the
 * HSTX pins (GPIO12-19) used by the HDMI milestone. */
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
/* Optional input that is high while the Wii is powered (WII_3V3_SENSE).
 * A negative value means "not wired": the console is assumed powered. */
#ifndef WII_POWER_SENSE_PIN
#define WII_POWER_SENSE_PIN -1
#endif

#define SPI_BAUD_HZ 1000000u
#define JOYBUS_PIO_CLOCK_HZ 8000000u
#define CONTROLLER_STALE_US 50000u
#define JOYBUS_END_OF_COMMAND 0xFFFFFFFFu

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

static uint spi_dma_channel;
static uint8_t spi_frame[WII_CONTROLLER_FRAME_SIZE];
static volatile uint32_t spi_rejected_frames;

static wii_controller_state_t gamepad_states[WII_CONTROLLER_PORT_COUNT];
static uint32_t gamepad_updated_us[WII_CONTROLLER_PORT_COUNT];
static uint8_t command_bytes[WII_CONTROLLER_PORT_COUNT][JOYBUS_MAX_COMMAND_BYTES];
static uint8_t command_lengths[WII_CONTROLLER_PORT_COUNT];
static bool command_overflow[WII_CONTROLLER_PORT_COUNT];
static bool origin_pending[WII_CONTROLLER_PORT_COUNT] = {
    true, true, true, true
};

static void restart_spi_dma(void) {
    /* Discard anything the previous transaction left in the RX FIFO. */
    while (spi_is_readable(spi0)) {
        (void)spi_get_hw(spi0)->dr;
    }
    dma_channel_set_write_addr(spi_dma_channel, spi_frame, false);
    dma_channel_set_trans_count(
        spi_dma_channel,
        WII_CONTROLLER_FRAME_SIZE,
        true
    );
}

/* Each frame is one chip-select assertion. On CS release, accept the buffer
 * only if exactly one full frame arrived, then re-arm. A lost or extra byte
 * therefore affects a single frame instead of desynchronising the stream. */
static void spi_cs_irq_handler(uint gpio, uint32_t events) {
    if (gpio != WII_SPI_CSN_PIN || (events & GPIO_IRQ_EDGE_RISE) == 0u) {
        return;
    }

    /* Let the DMA move the final byte out of the FIFO if it is still there. */
    for (uint spin = 0; spin < 64u &&
                        dma_channel_is_busy(spi_dma_channel) &&
                        spi_is_readable(spi0);
         ++spin) {
        tight_loop_contents();
    }

    const bool complete = !dma_channel_is_busy(spi_dma_channel) &&
                          (dma_channel_hw_addr(spi_dma_channel)->transfer_count &
                           0x0FFFFFFFu) == 0u;  /* RP2350: bits 31..28 = MODE */
    dma_channel_abort(spi_dma_channel);

    wii_controller_state_t decoded;
    if (complete &&
        wii_controller_decode_frame(spi_frame, sizeof(spi_frame), &decoded)) {
        gamepad_states[decoded.port] = decoded;
        gamepad_updated_us[decoded.port] = time_us_32();
    } else {
        ++spi_rejected_frames;
    }
    restart_spi_dma();
}

static void configure_spi_receiver(void) {
    spi_init(spi0, SPI_BAUD_HZ);
    /* Mode 3: the PL022 slave in CPHA=0 expects CS to toggle between bytes,
     * but Linux spidev keeps CS asserted for a whole transfer. */
    spi_set_format(spi0, 8, SPI_CPOL_1, SPI_CPHA_1, SPI_MSB_FIRST);
    spi_set_slave(spi0, true);
    gpio_set_function(WII_SPI_RX_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_CSN_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_SCK_PIN, GPIO_FUNC_SPI);
    gpio_set_function(WII_SPI_TX_PIN, GPIO_FUNC_SPI);

    spi_dma_channel = dma_claim_unused_channel(true);
    dma_channel_config config = dma_channel_get_default_config(spi_dma_channel);
    channel_config_set_transfer_data_size(&config, DMA_SIZE_8);
    channel_config_set_read_increment(&config, false);
    channel_config_set_write_increment(&config, true);
    channel_config_set_dreq(&config, DREQ_SPI0_RX);
    dma_channel_configure(
        spi_dma_channel,
        &config,
        spi_frame,
        &spi_get_hw(spi0)->dr,
        WII_CONTROLLER_FRAME_SIZE,
        true
    );

    /* GPIO edge interrupts work while the pin is assigned to SPI. */
    gpio_set_irq_enabled_with_callback(
        WII_SPI_CSN_PIN,
        GPIO_IRQ_EDGE_RISE,
        true,
        spi_cs_irq_handler
    );
}

static void configure_power_sense(void) {
#if WII_POWER_SENSE_PIN >= 0
    gpio_init(WII_POWER_SENSE_PIN);
    gpio_set_dir(WII_POWER_SENSE_PIN, GPIO_IN);
    /* Pull-down only: never source current into an unpowered console. */
    gpio_pull_down(WII_POWER_SENSE_PIN);
#endif
}

static bool wii_powered(void) {
#if WII_POWER_SENSE_PIN >= 0
    return gpio_get(WII_POWER_SENSE_PIN);
#else
    return true;
#endif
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
        sm_config_set_jmp_pin(config, pin);
        sm_config_set_set_pins(config, pin, 1u);
        sm_config_set_sideset_pins(config, pin);
        sm_config_set_in_shift(config, false, true, 8u);
        sm_config_set_out_shift(config, false, true, 32u);
        sm_config_set_clkdiv(
            config,
            (float)clock_get_hz(clk_sys) / (float)JOYBUS_PIO_CLOCK_HZ
        );

        pio_gpio_init(joybus_pio, pin);
        /* The console provides the pull-up. A local pull-up would back-power
         * the console's pins while it is off. */
        gpio_disable_pulls(pin);
        gpio_set_drive_strength(pin, GPIO_DRIVE_STRENGTH_12MA);
        pio_sm_set_pins_with_mask(joybus_pio, sm, 0u, 1u << pin);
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
        pio_sm_put(joybus_pio, sm, words[index]);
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
    uint8_t response[WII_JOYBUS_MAX_RESPONSE_BYTES];
    const wii_controller_state_t state = current_gamepad_state(port);
    const size_t response_length = wii_joybus_handle_command(
        command,
        length,
        &state,
        &origin_pending[port],
        response
    );
    if (response_length != 0u) {
        send_joybus_response(port, response, response_length);
    }
}

static void service_joybus_input(void) {
    const bool powered = wii_powered();
    for (uint port = 0; port < WII_CONTROLLER_PORT_COUNT; ++port) {
        const uint sm = joybus_sms[port];
        while (pio_sm_get_rx_fifo_level(joybus_pio, sm) > 0u) {
            const uint32_t word = pio_sm_get(joybus_pio, sm);
            if (word == JOYBUS_END_OF_COMMAND) {
                if (powered && !command_overflow[port] &&
                    command_lengths[port] > 0u) {
                    handle_joybus_command(
                        (uint8_t)port,
                        command_bytes[port],
                        command_lengths[port]
                    );
                }
                command_lengths[port] = 0u;
                command_overflow[port] = false;
            } else if (command_lengths[port] < JOYBUS_MAX_COMMAND_BYTES) {
                command_bytes[port][command_lengths[port]++] = (uint8_t)word;
            } else {
                command_overflow[port] = true;
            }
        }
    }
}

int main(void) {
    configure_power_sense();
    configure_spi_receiver();
    configure_joybus();

    while (true) {
        service_joybus_input();
        tight_loop_contents();
    }
}
