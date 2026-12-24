import time
import os
import socket
import subprocess
from pathlib import Path

import numpy as np
import sherpa_onnx
import sounddevice as sd

import queue
import signal
import threading

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")
from gi.repository import Gtk, GLib, AyatanaAppIndicator3 as AppIndicator

DATA = Path.home() / ".local/share/dictate"

M = DATA / "model"
SOCK = os.path.join(os.environ["XDG_RUNTIME_DIR"], "dictate.sock")
RATE = 16000

recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
    encoder=str(M / "encoder.int8.onnx"),
    decoder=str(M / "decoder.int8.onnx"),
    joiner=str(M / "joiner.int8.onnx"),
    tokens=str(M / "tokens.txt"),

    model_type="nemo_transducer",
    num_threads=4,
)

mic = None
chunks = []

def notify(message):
    subprocess.run(["notify-send", "-t", "1500", "-h", "string:x-canonical-private-synchronous:dictate", "Dictate", message])

def on_audio(data, frames, time_info, status):
    chunks.append(data.copy())

def transcribe(audio):
    stream = recognizer.create_stream()
    stream.accept_waveform(RATE, audio)
    recognizer.decode_stream(stream)
    return stream.result.text.strip()


def toggle_dictation():
    global mic
    if mic is None:
        chunks.clear()
        mic = sd.InputStream(samplerate=RATE, channels=1, dtype="float32", callback=on_audio)
        mic.start()
        notify("Listening...")
        return

    mic.stop()
    mic.close()
    mic = None
    text = transcribe(np.concatenate(chunks)[:, 0]) if chunks else ""
    if text:
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "5", "--", text + " "])
    else:
        notify("Heard nothing")

DRY_RUN = os.environ.get("DICTATE_DRY_RUN") == "1"

def open_windows():
    """Return {window id: wmctrl line} for real app windows"""
    for attempt in range(5):
        time.sleep(0.3)
        result = subprocess.run(["wmctrl", "-l"], capture_output=True, text=True)
        if result.returncode == 0:
            break
        print("wmctrl failed:", result.stderr)
    else:
        raise RuntimeError("Could not list windows")

    windows = {}
    for line in result.stdout.splitlines():
        wid = line.split()[0]
        kind = subprocess.run(["xprop", "-id", wid, "_NET_WM_WINDOW_TYPE"], capture_output=True, text=True).stdout
        if "_DESKTOP" in kind or "_DOCK" in kind or "@!" in line or "Desktop Icons" in line:
            continue
        windows[wid] = line
    return windows

def shutdown(action="poweroff"):
    name = "Restart" if action == "reboot" else "Shutdown"
    ok_label = "Restart now" if action == "reboot" else "Shutdown now"
    answer = subprocess.run([
        "zenity", "--question", "--title=Dictate",
        f"--text={name} in 5 seconds",
        f"--ok-label={ok_label}", "--cancel-label=Cancel",
        "--default-cancel", "--timeout=5"]).returncode

    if answer not in (0, 5): # 0 = button, 5 = timed out
        notify(f"{name} cancelled")
        return
    if DRY_RUN:
        windows = open_windows()
        print("Would close:", *windows.values(), sep="\n")
        notify(f"Dry run: would close {len(open_windows())} windows")
        return

    for wid in open_windows():
        subprocess.run(["wmctrl", "-ic", wid])
    for _ in range(30):
        time.sleep(0.5)
        if not open_windows():
            subprocess.run(["systemctl", action])
            return
    notify(f"{name} cancelled: some windows are still open")

def listen_once():
    """Record until 1s of silence. Returns None if no word is spoken"""
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = str(M.parent / "silero_vad.onnx")
    config.silero_vad.min_silence_duration = 1.0
    config.sample_rate = RATE
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=30)

    start = time.time()
    heard = False
    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32") as stream:
        while time.time() - start < 10:
            data, _ = stream.read(512)
            vad.accept_waveform(data[:, 0])
            heard = heard or vad.is_speech_detected()
            if not vad.empty():
                return np.array(vad.front.samples, dtype=np.float32)
            if not heard and time.time() - start > 5:
                break
    return None

def run_command():
    if mic is not None:
        notify("Stop dictation first")
        return
    notify("Say a command...")
    audio = listen_once()
    text = transcribe(audio) if audio is not None else ""
    word = "".join(c for c in text.lower() if c.isalpha())
    if word == "shutdown":
        shutdown()
    elif word == "restart" or word == "reboot":
        shutdown("reboot")
    else:
        notify(f"Unknown command: {text}" if text else "Heard nothing")

def make_icon(name, colour):
    path = Path(os.environ["XDG_RUNTIME_DIR"]) / f"dictate-{name}.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22">'
        f'<rect x="8" y="2" width="6" height="11" rx="3" fill="{colour}"/>'
        f'<path d="M5 10a6 6 0 0 0 12 0M11 16v4M7 20h8" fill="none" '
        f'stroke="{colour}" stroke-width="2"/></svg>')
    return str(path)


IDLE = make_icon("mid-idle", "#ffffff")
jobs = queue.Queue()
ACTIVE = make_icon("mic_active", "#ff4444")

def set_state(active, recording):
    indicator.set_icon_full(ACTIVE if active else IDLE, "Dictate")
    dictate_item.set_label("Stop dictation" if recording else "Start dictation")

def worker():
    while True:
        command = jobs.get()
        try:
            if command == "dictate":
                time.sleep(0.3)     # wait a little for menu to close and return focus
                toggle_dictation()
            elif command == "command":
                if mic is None:
                    GLib.idle_add(set_state, True, False)
                run_command()
        except Exception as error:
            print(error)
            notify(f"Error: {error}")
        GLib.idle_add(set_state, mic is not None, mic is not None)

def serve():
    if os.path.exists(SOCK):
        os.unlink(SOCK)

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCK)
    server.listen()
    print("Ready")

    while True:
        conn, _ = server.accept()
        with conn:
            jobs.put(conn.recv(64).decode())


def menu_item(label, action):
    item = Gtk.MenuItem(label=label)
    item.connect("activate", lambda _: action())
    menu.append(item)
    return item

indicator = AppIndicator.Indicator.new("dictate", IDLE, AppIndicator.IndicatorCategory.APPLICATION_STATUS)
indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)

menu = Gtk.Menu()
dictate_item = menu_item("Start dictation", lambda: jobs.put("dictate"))
menu_item("Run command", lambda: jobs.put("command"))
menu_item("Quit", Gtk.main_quit)
menu.show_all()
indicator.set_menu(menu)


threading.Thread(target=worker, daemon=True).start()
threading.Thread(target=serve, daemon=True).start()
signal.signal(signal.SIGINT, signal.SIG_DFL)    # to keep ctrl+c working
Gtk.main()