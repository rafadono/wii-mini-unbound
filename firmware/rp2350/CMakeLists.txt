cmake_minimum_required(VERSION 3.13)

if(NOT DEFINED PICO_BOARD)
    set(PICO_BOARD pico2)
endif()

include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(wii_mini_unbound_rp2350 C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

set(WII_SPI_RX_PIN 0 CACHE STRING "SPI0 RX pin (Pico 2 bench default)")
set(WII_SPI_CSN_PIN 1 CACHE STRING "SPI0 CSn pin (Pico 2 bench default)")
set(WII_SPI_SCK_PIN 2 CACHE STRING "SPI0 SCK pin (Pico 2 bench default)")
set(WII_SPI_TX_PIN 3 CACHE STRING "SPI0 TX pin (Pico 2 bench default)")
set(WII_JOYBUS_PORT0_PIN 8 CACHE STRING "Joybus port 0 data pin (Pico 2 bench default)")
set(WII_JOYBUS_PORT1_PIN 9 CACHE STRING "Joybus port 1 data pin (Pico 2 bench default)")
set(WII_JOYBUS_PORT2_PIN 10 CACHE STRING "Joybus port 2 data pin (Pico 2 bench default)")
set(WII_JOYBUS_PORT3_PIN 11 CACHE STRING "Joybus port 3 data pin (Pico 2 bench default)")
set(WII_POWER_SENSE_PIN -1 CACHE STRING "WII_3V3_SENSE input GPIO, -1 if not wired")

add_executable(wii_controller_link_probe
    src/controller_protocol.c
    src/joybus_report.c
    src/controller_link_probe.c
)

target_include_directories(wii_controller_link_probe PRIVATE include)
target_compile_definitions(wii_controller_link_probe PRIVATE
    WII_SPI_RX_PIN=${WII_SPI_RX_PIN}
    WII_SPI_CSN_PIN=${WII_SPI_CSN_PIN}
    WII_SPI_SCK_PIN=${WII_SPI_SCK_PIN}
    WII_SPI_TX_PIN=${WII_SPI_TX_PIN}
)
target_link_libraries(wii_controller_link_probe
    pico_stdlib
    hardware_spi
)

pico_enable_stdio_usb(wii_controller_link_probe 1)
pico_enable_stdio_uart(wii_controller_link_probe 0)
pico_add_extra_outputs(wii_controller_link_probe)

add_executable(wii_stage2_controller_emulator
    src/controller_protocol.c
    src/joybus_report.c
    src/joybus_wire.c
    src/joybus_command.c
    src/joybus_emulator.c
)
pico_generate_pio_header(
    wii_stage2_controller_emulator
    ${CMAKE_CURRENT_LIST_DIR}/src/joybus.pio
)
target_include_directories(wii_stage2_controller_emulator PRIVATE include)
target_compile_definitions(wii_stage2_controller_emulator PRIVATE
    WII_SPI_RX_PIN=${WII_SPI_RX_PIN}
    WII_SPI_CSN_PIN=${WII_SPI_CSN_PIN}
    WII_SPI_SCK_PIN=${WII_SPI_SCK_PIN}
    WII_SPI_TX_PIN=${WII_SPI_TX_PIN}
    WII_JOYBUS_PORT0_PIN=${WII_JOYBUS_PORT0_PIN}
    WII_JOYBUS_PORT1_PIN=${WII_JOYBUS_PORT1_PIN}
    WII_JOYBUS_PORT2_PIN=${WII_JOYBUS_PORT2_PIN}
    WII_JOYBUS_PORT3_PIN=${WII_JOYBUS_PORT3_PIN}
    WII_POWER_SENSE_PIN=${WII_POWER_SENSE_PIN}
)
target_link_libraries(wii_stage2_controller_emulator
    pico_stdlib
    hardware_dma
    hardware_gpio
    hardware_irq
    hardware_pio
    hardware_spi
)
pico_enable_stdio_usb(wii_stage2_controller_emulator 0)
pico_enable_stdio_uart(wii_stage2_controller_emulator 0)
pico_add_extra_outputs(wii_stage2_controller_emulator)

add_executable(wii_hstx_colorbar
    src/hstx_colorbar.c
)
target_link_libraries(wii_hstx_colorbar
    pico_stdlib
    hardware_dma
    hardware_gpio
    hardware_irq
)
pico_enable_stdio_usb(wii_hstx_colorbar 0)
pico_enable_stdio_uart(wii_hstx_colorbar 0)
pico_add_extra_outputs(wii_hstx_colorbar)
