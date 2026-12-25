#!/bin/bash
set -euo pipefail
DATA="$HOME/.local/share/dictate"

pkill -f "$DATA/app/daemon.py" || true
[ ! -f "$DATA/app/hotkeys.py" ] || /usr/bin/python3 "$DATA/app/hotkeys.py" remove
rm -f "$HOME/.config/autostart/dictate.desktop"
rm -rf "$DATA/app"

read -rp "Delete the downloaded models too? [y/n] " answer
[ "$answer" != "y" ] || rm -rf "$DATA"
rm -f "$HOME/.local/bin/dictate" "$HOME/.local/share/applications/dictate.desktop"
echo "Successfully Uninstalled."