# Dictate

Type or give commands to execute with your voice.

## Description
- This is an offline voice typing and voice commands tool built for Ubuntu
- Audio stays on the computer

## Features
- Uses NVIDIA Parakeet v2 0.6b (Speech-to-text model) with Sherpa-ONNX
- Autostarts on Login
- Topbar mic icon with the options: Dictation, Command, Quit
- Use GUI or Shortcut key(Super+D) to activate dictation mode.
    - Languages supported: English
- Use GUI or Shortcut key(Ctrl+Super+D) to activate command mode.
    - Command currently coded: Shutdown, Restart/Reboot
    - Shutdown: waits for 5s (shows gui window to cancel or shutdown now), then closes all open windows non-forcefull, is some windows requires saving, it waits for 15s, if any window remains open, shutdown is cancelled.
    - Restart/Reboot: Same as shutdown, but for reboot.

## Shortcut Keys
- **Super+D**: start dictation, press again to type the text at your cursor
- **Ctrl+Super+D**: start command mode, say the command within 5s

## Requirements
- Ubuntu 24.04
- GNOME, X11 (Wayland currently not supported)
- x86_64

## Setup

### Install / Uninstall
- #### Using **install.sh**
    ```bash
    git clone https://github.com/shashankguptadev/dictate.git
    cd dictate
    ./install.sh
    ```
    **Uninstall**: `./uninstall.sh`

- #### Using **.deb**
    Download .deb file from the release page, then:
    ```bash
    sudo apt install ./dictate_1.0.3_amd64.deb
    dictate-setup
    dictate
    ```
    **Uninstall**: `dictate-setup --remove`, then `sudo apt remove dictate`.

The first install downloads the speech model.
Open Dictate from the app menu. It also starts at every login.

If you let Dictate take over Super+D, restore "show desktop" in Settings.

## Troubleshooting
Check the log: `cat ~/.local/share/dictate/dictate.log`

## Credits
- [Parakeet TDT 0.6B v2](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2) by NVIDIA, CC BY 4.0 (int8 ONNX conversion from sherpa-onnx)
- [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), Apache 2.0
- [Silero VAD](https://github.com/snakers4/silero-vad), MIT