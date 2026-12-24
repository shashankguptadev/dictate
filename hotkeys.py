import re
import sys
from gi.repository import Gio

MEDIA = "org.gnome.settings-daemon.plugins.media-keys"
BASE = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
OURS = {"dictate": ("Dictate", "<Super>d"), "command": ("Voice command", "<Control><Super>d")}

def norm(key):
    key = key.lower().replace("<primary>", "<control>")
    return sorted(re.findall(r"<[^>]+>|[^<>]+$", key))

def confirm(question):
    return input(question + " [y/n] ").strip().lower() == "y"

def custom(path):
    return Gio.Settings.new_with_path(MEDIA + ".custom-keybinding", path)

media = Gio.Settings.new(MEDIA)
ours = [f"{BASE}dictate-{name}/" for name in OURS]
paths = [p for p in media.get_strv("custom-keybindings") if p not in ours]

if sys.argv[1] == "add":
    wm = Gio.Settings.new("org.gnome.desktop.wm.keybindings")
    for name, (label, key) in OURS.items():
        taken = [k for k in wm.get_strv("show-desktop") if norm(k) == norm(key)]
        if taken:
            if not confirm(f"{key} shows the desktop. Replace it?"):
                continue
            wm.set_strv("show-desktop", [k for k in wm.get_strv("show-desktop") if k not in taken])

        clash = [p for p in paths if norm(custom(p).get_string("binding")) == norm(key)]
        if clash:
            old = custom(clash[0]).get_string("command")
            if "ctl.py" not in old and not confirm(f"{key} runs '{old}'. Replace it?"):
                continue
            paths = [p for p in paths if p not in clash]
        path = f"{BASE}dictate-{name}/"
        entry = custom(path)
        entry.set_string("name", label)
        entry.set_string("command", f'python3 "{sys.argv[2]}" {name}')
        entry.set_string("binding", key)
        paths.append(path)

media.set_strv("custom-keybindings", paths)
Gio.Settings.sync()