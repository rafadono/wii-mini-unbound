# Pi Zero 2 W Software

Services planned for the Pi Zero 2 W: USB-Ethernet gadget with Wi-Fi forwarding, SFTP/Samba access to the internal USB drive, Bluetooth controller transport over SPI to the RP2350B, and guarded USB mux control. AX88772 compatibility and transparent Wi-Fi bridging are unverified.

See [design.md](design.md) for the initial architecture, staged implementation plan, interfaces, and validation gates.

On the Pi, run `python3 tools/stage1_preflight.py` for read-only checks of Wi-Fi routing, active USB gadget state, root mount mode, and the SSH service. The AX88772 compatibility gate remains explicitly blocked until tested with the target Wii; the tool does not configure the Pi or claim compatibility.

Run the host-side tests from the repository root with `python3 -m unittest discover -s software/pi-zero/tests -v`.

The model-agnostic storage policy and ordered lifecycle coordinator live in `src/wii_mini_unbound/storage_policy.py` and `src/wii_mini_unbound/storage_coordinator.py`. Host-mode switching, mounting, unmounting, and returning to console mode are gated on fresh confirmed state. `authorize_wii_power_on` also blocks a software power-on request unless the drive is unmounted and console USB mode is confirmed. These are tested core interfaces only: no GPIO, USB-mux, power-control, or filesystem adapter is included or enabled until the board wiring and interlock behavior are verified.

`tools/stage1_network.py` previews an opt-in NetworkManager profile for routed/NAT sharing from a USB Ethernet gadget to the Pi's Wi-Fi. Example preview: `python3 tools/stage1_network.py --wifi-interface wlan0 --gadget-interface usb0`. Review the output and use `--apply` only on the Pi to create/activate the profile. It preserves Wi-Fi as the Pi's default route, does not configure the USB gadget itself, and does not provide AX88772 emulation.

The Stage 2 controller path uses a canonical, model-independent state and version-1 28-byte SPI frame in `controller_protocol.py`. The SDL GameController adapter assigns up to four mapped controllers to ports 0–3. This targets SDL's common mapping layer rather than a specific DInput/XInput/Switch protocol; unrecognized devices need an SDL mapping. Pair devices using the Pi's normal Bluetooth tools, then from `software/pi-zero` run `uv sync --frozen` and `uv run wii-mini-controller-bridge`. An extra SDL mapping database can be passed with `--mapping-database`. The SPI defaults (bus 0, device 0, mode 0, 1 MHz) are a bench profile, not verified board wiring.

The root `compose.yaml` runs the controller bridge in Docker, maps `/dev/spidev0.0` and the host's `/dev/input` devices, and does not configure Bluetooth pairing or host networking. Enable SPI and pair the controllers on Raspberry Pi OS before starting it with `docker compose up --build -d`; inspect it with `docker compose logs -f controller-bridge`. Override `SPI_DEVICE_PATH`, `SPI_BUS`, `SPI_DEVICE`, `SPI_SPEED_HZ`, or `CONTROLLER_RATE_HZ` if the host uses different SPI settings. The NetworkManager setup in `tools/stage1_network.py` remains a host operation and is not run by Compose.

To install the manual, read-only preflight as a systemd oneshot on Raspberry Pi OS, run `sudo sh software/pi-zero/scripts/install_stage1_preflight.sh` from the repository root, then start `wii-mini-stage1-preflight.service` and inspect its journal. The installer does not enable the service or change network, USB, or storage configuration.
