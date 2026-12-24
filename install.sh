#!/bin/bash

set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DATA="$HOME/.local/share/dictate"
APP="$DATA/app"
URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models"
NAME="sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"

[ "$EUID" -ne 0 ] || { echo "Run without sudo."; exit 1; }
[ "${XDG_SESSION_TYPE:-}" = "x11" ] || { echo "Only X11 is supported for now."; exit 1; }

sudo apt update
sudo apt install -y python3-venv python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 xdotool wmctrl x11-utils zenity libportaudio2 libnotify-bin curl bzip2

mkdir -p "$APP" "$HOME/.config/autostart"
cp "$SRC"/{daemon.py,ctl.py,hotkeys.py,requirements.txt} "$APP"
/usr/bin/python3 -m venv --system-site-packages "$APP/venv"
"$APP/venv/bin/pip" install -r "$APP/requirements.txt"

if [ ! -d "$DATA/model" ]; then
    TMP="$(mktemp -d)"
    curl -fL "$URL/$NAME.tar.bz2" | tar xj -C "$TMP"
    mv "$TMP/$NAME" "$DATA/model"
    rm -rf "$TMP"
fi
if [ ! -f "$DATA/silero_vad.onnx" ]; then
    curl -fL "$URL/silero_vad.onnx" -o "$DATA/silero_vad.part"
    mv "$DATA/silero_vad.part" "$DATA/silero_vad.onnx"
fi

cat > "$HOME/.config/autostart/dictate.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Dictate
Exec=sh -c 'exec "$APP/venv/bin/python" -u "$APP/daemon.py" > "$DATA/dictate.log" 2>&1'
EOF

/usr/bin/python3 "$APP/hotkeys.py" add "$APP/ctl.py"
echo "Done. Log out, then Log back in to start Dictate."