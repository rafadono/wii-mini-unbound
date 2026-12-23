/*
 * HSTX timing and TMDS register configuration are adapted from the Raspberry
 * Pi pico-examples DVI HSTX encoder example; see LICENSES/BSD-3-Clause.txt.
 * The line source here is generated color bars rather than a framebuffer.
 */
#include <stdbool.h>
#include <stdint.h>

#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/irq.h"
#include "hardware/structs/bus_ctrl.h"
#include "hardware/structs/hstx_ctrl.h"
#include "hardware/structs/hstx_fifo.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"

#define WIDTH 640u
#define HEIGHT 480u
#define H_FRONT 16u
#define H_SYNC 96u
#define H_BACK 48u
#define V_FRONT 10u
#define V_SYNC 2u
#define V_BACK 33u
#define TOTAL_LINES (V_FRONT + V_SYNC + V_BACK + HEIGHT)
#define ACTIVE_START (V_FRONT + V_SYNC + V_BACK)

#define TMDS_CTRL_00 0x354u
#define TMDS_CTRL_01 0x0ABu
#define TMDS_CTRL_10 0x154u
#define TMDS_CTRL_11 0x2ABu
#define SYNC_V0_H0 (TMDS_CTRL_00 | (TMDS_CTRL_00 << 10u) | (TMDS_CTRL_00 << 20u))
#define SYNC_V0_H1 (TMDS_CTRL_01 | (TMDS_CTRL_00 << 10u) | (TMDS_CTRL_00 << 20u))
#define SYNC_V1_H0 (TMDS_CTRL_10 | (TMDS_CTRL_00 << 10u) | (TMDS_CTRL_00 << 20u))
#define SYNC_V1_H1 (TMDS_CTRL_11 | (TMDS_CTRL_00 << 10u) | (TMDS_CTRL_00 << 20u))

#define HSTX_CMD_RAW_REPEAT (0x1u << 12u)
#define HSTX_CMD_TMDS (0x2u << 12u)
#define HSTX_CMD_NOP (0xFu << 12u)

static const uint32_t line_vsync_off[] = {
    HSTX_CMD_RAW_REPEAT | H_FRONT,
    SYNC_V1_H1,
    HSTX_CMD_RAW_REPEAT | H_SYNC,
    SYNC_V1_H0,
    HSTX_CMD_RAW_REPEAT | (H_BACK + WIDTH),
    SYNC_V1_H1,
    HSTX_CMD_NOP
};

static const uint32_t line_vsync_on[] = {
    HSTX_CMD_RAW_REPEAT | H_FRONT,
    SYNC_V0_H1,
    HSTX_CMD_RAW_REPEAT | H_SYNC,
    SYNC_V0_H0,
    HSTX_CMD_RAW_REPEAT | (H_BACK + WIDTH),
    SYNC_V0_H1,
    HSTX_CMD_NOP
};

static const uint32_t active_line_commands[] = {
    HSTX_CMD_RAW_REPEAT | H_FRONT,
    SYNC_V1_H1,
    HSTX_CMD_NOP,
    HSTX_CMD_RAW_REPEAT | H_SYNC,
    SYNC_V1_H0,
    HSTX_CMD_NOP,
    HSTX_CMD_RAW_REPEAT | H_BACK,
    SYNC_V1_H1,
    HSTX_CMD_TMDS | WIDTH
};

static uint32_t colorbar_line[WIDTH / sizeof(uint32_t)];
static uint8_t dma_channels[2];
static bool dma_pong;
static bool active_commands_posted;
static uint32_t scanline = 2;

static uint8_t rgb332(uint8_t red, uint8_t green, uint8_t blue) {
    return (uint8_t)(((red & 0xC0u) >> 6u) |
                     ((green & 0xE0u) >> 3u) |
                     (blue & 0xE0u));
}

static void build_colorbar_line(void) {
    static const uint8_t colors[8][3] = {
        {255u, 255u, 255u},
        {255u, 255u, 0u},
        {0u, 255u, 255u},
        {0u, 255u, 0u},
        {255u, 0u, 255u},
        {255u, 0u, 0u},
        {0u, 0u, 255u},
        {0u, 0u, 0u}
    };

    for (uint32_t x = 0; x < WIDTH; x += 4u) {
        uint32_t packed = 0;
        for (uint32_t pixel = 0; pixel < 4u; ++pixel) {
            const uint32_t bar = (x + pixel) / (WIDTH / 8u);
            const uint8_t value = rgb332(
                colors[bar][0],
                colors[bar][1],
                colors[bar][2]
            );
            packed |= (uint32_t)value << (pixel * 8u);
        }
        colorbar_line[x / 4u] = packed;
    }
}

static void dma_irq_handler(void) {
    const uint8_t channel_number = dma_channels[dma_pong ? 1u : 0u];
    dma_channel_hw_t *channel = &dma_hw->ch[channel_number];
    dma_hw->intr = 1u << channel_number;
    dma_pong = !dma_pong;

    if (scanline >= V_FRONT && scanline < V_FRONT + V_SYNC) {
        channel->read_addr = (uintptr_t)line_vsync_on;
        channel->transfer_count = count_of(line_vsync_on);
    } else if (scanline < ACTIVE_START) {
        channel->read_addr = (uintptr_t)line_vsync_off;
        channel->transfer_count = count_of(line_vsync_off);
    } else if (!active_commands_posted) {
        channel->read_addr = (uintptr_t)active_line_commands;
        channel->transfer_count = count_of(active_line_commands);
        active_commands_posted = true;
    } else {
        channel->read_addr = (uintptr_t)colorbar_line;
        channel->transfer_count = WIDTH / sizeof(uint32_t);
        active_commands_posted = false;
    }

    if (!active_commands_posted) {
        scanline = (scanline + 1u) % TOTAL_LINES;
    }
}

static void configure_hstx(void) {
    hstx_ctrl_hw->expand_tmds =
        2u << HSTX_CTRL_EXPAND_TMDS_L2_NBITS_LSB |
        0u << HSTX_CTRL_EXPAND_TMDS_L2_ROT_LSB |
        2u << HSTX_CTRL_EXPAND_TMDS_L1_NBITS_LSB |
        29u << HSTX_CTRL_EXPAND_TMDS_L1_ROT_LSB |
        1u << HSTX_CTRL_EXPAND_TMDS_L0_NBITS_LSB |
        26u << HSTX_CTRL_EXPAND_TMDS_L0_ROT_LSB;
    hstx_ctrl_hw->expand_shift =
        4u << HSTX_CTRL_EXPAND_SHIFT_ENC_N_SHIFTS_LSB |
        8u << HSTX_CTRL_EXPAND_SHIFT_ENC_SHIFT_LSB |
        1u << HSTX_CTRL_EXPAND_SHIFT_RAW_N_SHIFTS_LSB |
        0u << HSTX_CTRL_EXPAND_SHIFT_RAW_SHIFT_LSB;
    hstx_ctrl_hw->csr = 0;
    hstx_ctrl_hw->csr =
        HSTX_CTRL_CSR_EXPAND_EN_BITS |
        5u << HSTX_CTRL_CSR_CLKDIV_LSB |
        5u << HSTX_CTRL_CSR_N_SHIFTS_LSB |
        2u << HSTX_CTRL_CSR_SHIFT_LSB |
        HSTX_CTRL_CSR_EN_BITS;

    hstx_ctrl_hw->bit[2] = HSTX_CTRL_BIT0_CLK_BITS;
    hstx_ctrl_hw->bit[3] = HSTX_CTRL_BIT0_CLK_BITS | HSTX_CTRL_BIT0_INV_BITS;
    static const uint8_t lane_to_output_bit[3] = {0u, 6u, 4u};
    for (uint32_t lane = 0; lane < 3u; ++lane) {
        const uint32_t bit = lane_to_output_bit[lane];
        const uint32_t selects =
            (lane * 10u) << HSTX_CTRL_BIT0_SEL_P_LSB |
            (lane * 10u + 1u) << HSTX_CTRL_BIT0_SEL_N_LSB;
        hstx_ctrl_hw->bit[bit] = selects;
        hstx_ctrl_hw->bit[bit + 1u] = selects | HSTX_CTRL_BIT0_INV_BITS;
    }

    for (uint32_t pin = 12u; pin <= 19u; ++pin) {
        gpio_set_function(pin, GPIO_FUNC_HSTX);
    }
}

static void configure_dma(void) {
    dma_channels[0] = (uint8_t)dma_claim_unused_channel(true);
    dma_channels[1] = (uint8_t)dma_claim_unused_channel(true);

    for (uint32_t index = 0; index < 2u; ++index) {
        const uint8_t channel = dma_channels[index];
        const uint8_t next = dma_channels[1u - index];
        dma_channel_config config = dma_channel_get_default_config(channel);
        channel_config_set_chain_to(&config, next);
        channel_config_set_dreq(&config, DREQ_HSTX);
        dma_channel_configure(
            channel,
            &config,
            &hstx_fifo_hw->fifo,
            line_vsync_off,
            count_of(line_vsync_off),
            false
        );
    }

    const uint32_t channel_mask =
        (1u << dma_channels[0]) | (1u << dma_channels[1]);
    dma_hw->ints0 = channel_mask;
    dma_hw->inte0 = channel_mask;
    irq_set_exclusive_handler(DMA_IRQ_0, dma_irq_handler);
    irq_set_enabled(DMA_IRQ_0, true);
    bus_ctrl_hw->priority =
        BUSCTRL_BUS_PRIORITY_DMA_W_BITS | BUSCTRL_BUS_PRIORITY_DMA_R_BITS;
    dma_channel_start(dma_channels[0]);
}

int main(void) {
    build_colorbar_line();
    configure_hstx();
    configure_dma();
    while (true) {
        __wfi();
    }
}
