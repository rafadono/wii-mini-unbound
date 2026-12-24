# FALLBACK PATH ONLY (spec revision 2.3: Pi + SPI + RP2350B Joybus).
# The Rev A board (spec 3.0) uses BlueRetro on an ESP32 for Joybus and assigns
# RP2350B GPIO28-31 to fan/PD/hub housekeeping; do not flash this profile to it.
# Signal pin map only; the custom board definition and flash layout remain TBD.
set(WII_SPI_RX_PIN 32 CACHE STRING "SPI0 RX GPIO32")
set(WII_SPI_CSN_PIN 33 CACHE STRING "SPI0 CSn GPIO33")
set(WII_SPI_SCK_PIN 34 CACHE STRING "SPI0 SCK GPIO34")
set(WII_SPI_TX_PIN 35 CACHE STRING "SPI0 TX GPIO35")
set(WII_JOYBUS_PORT0_PIN 28 CACHE STRING "Wii Mini Joybus port 1")
set(WII_JOYBUS_PORT1_PIN 29 CACHE STRING "Wii Mini Joybus port 2")
set(WII_JOYBUS_PORT2_PIN 30 CACHE STRING "Wii Mini Joybus port 3")
set(WII_JOYBUS_PORT3_PIN 31 CACHE STRING "Wii Mini Joybus port 4")
set(WII_POWER_SENSE_PIN 36 CACHE STRING "WII_3V3_SENSE input (proposed)")
