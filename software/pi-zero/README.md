# Pi Zero 2 W Software

Services planned for the Pi Zero 2 W: USB-Ethernet gadget with Wi-Fi forwarding, SFTP/Samba access to the internal USB drive, Bluetooth controller transport over SPI to the RP2350B, and guarded USB mux control. AX88772 compatibility and transparent Wi-Fi bridging are unverified.

See [design.md](design.md) for the initial architecture, staged implementation plan, interfaces, and validation gates.

On the Pi, run `python3 tools/stage1_preflight.py` for read-only checks of Wi-Fi routing, active USB gadget state, root mount mode, and the SSH service. The AX88772 compatibility gate remains explicitly blocked until tested with the target Wii; the tool does not configure the Pi or claim compatibility.

Run the host-side tests from the repository root with `python3 -m unittest discover -s software/pi-zero/tests -v`.

The model-agnostic storage policy and ordered lifecycle coordinator live in `src/wii_mini_unbound/storage_policy.py` and `src/wii_mini_unbound/storage_coordinator.py`. Host-mode switching, mounting, unmounting, and returning to console mode are gated on fresh confirmed state. `authorize_wii_power_on` also blocks a software power-on request unless the drive is unmounted and console USB mode is confirmed. These are tested core interfaces only: no GPIO, USB-mux, power-control, or filesystem adapter is included or enabled until the board wiring and interlock behavior are verified.

To install the manual, read-only preflight as a systemd oneshot on Raspberry Pi OS, run `sudo sh software/pi-zero/scripts/install_stage1_preflight.sh` from the repository root, then start `wii-mini-stage1-preflight.service` and inspect its journal. The installer does not enable the service or change network, USB, or storage configuration.
