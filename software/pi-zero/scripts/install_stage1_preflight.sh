#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this installer with sudo." >&2
    exit 1
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
pi_zero_dir=$(CDPATH= cd -- "$script_dir/.." && pwd)
install_dir=/opt/wii-mini-unbound/software/pi-zero

install -d "$install_dir/tools" /etc/systemd/system
install -m 0755 "$pi_zero_dir/tools/stage1_preflight.py" "$install_dir/tools/stage1_preflight.py"
install -m 0644 "$pi_zero_dir/systemd/wii-mini-stage1-preflight.service" \
    /etc/systemd/system/wii-mini-stage1-preflight.service

systemctl daemon-reload
echo "Installed. Run: systemctl start wii-mini-stage1-preflight.service"
echo "Review: journalctl -u wii-mini-stage1-preflight.service"
