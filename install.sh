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
sudo apt install -y python3-venv python3-numpy python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 xdotool wmctrl x11-utils zenity libportaudio2 libnotify-bin curl bzip2

mkdir -p "$APP" "$HOME/.config/autostart"
cp "$SRC"/{daemon.py,ctl.py,hotkeys.py,requirements.txt,dictate_icon.png} "$APP"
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

BIN="$HOME/.local/bin/dictate"
MENU="$HOME/.local/share/applications/dictate.desktop"
mkdir -p "$(dirname "$BIN")" "$(dirname "$MENU")"

cat > "$BIN" << EOF
#!/bin/bash
pgrep -u "\$EUID" -f "$APP/daemon.py" > /dev/null && exit 0
setsid -f "$APP/venv/bin/python" -u "$APP/daemon.py" > "$DATA/dictate.log" 2>&1
EOF
chmod +x "$BIN"

cat > "$MENU" << EOF
[Desktop Entry]
Type=Application
Name=Dictate
Exec="$BIN"
Icon=$APP/dictate_icon.png
Terminal=false
EOF
cp "$MENU" "$HOME/.config/autostart/dictate.desktop"

pkill -f "$APP/daemon.py" || true
/usr/bin/python3 "$APP/hotkeys.py" add "$APP/ctl.py"
echo "Successfully installed.\nRun using: ~/.local/bin/dictate or click on app icon"