# OpenDeck

**A lightweight control deck for Linux, optimized for USB.** Turn your Android phone into a panel of custom buttons for your desktop.

The Android app is just **2.04 MiB**. It draws your deck locally and caches each custom image for the duration of the USB connection. Your commands stay on your PC. No Wi-Fi, account or cloud service required.

## ON HYPRLAND? I RECOMMEND [AWT](https://github.com/Delta-GMDV/anything-with-terminal)

Record clicks, keyboard shortcuts and scrolling, then replay them with one tap in OpenDeck.

## Install with one command

Run this as your desktop user with Git installed.

```sh
git clone https://github.com/Delta-GMDV/OpenDeck.git && ./OpenDeck/install.sh
```

The installer checks for Python, PySide6 and Android Debug Bridge (ADB). Only the system package manager uses sudo.

| Distribution | Installer |
| --- | --- |
| Arch, CachyOS, Manjaro | pacman |
| Debian, Ubuntu and derivatives | apt |
| Fedora | dnf |

If Debian or Ubuntu lacks PySide6 packages, OpenDeck installs Qt in its own Python environment. On other distributions, install the dependencies yourself and run `./install.sh`. To update an existing checkout, run `git pull --ff-only && ./install.sh` inside the OpenDeck folder and restart the app.

## Your first key

Click **Add key** and type a command in the text box below **Corners**. Tap the button on your phone to run it on Linux.

| Action | Command |
| --- | --- |
| Open your home folder | `xdg-open "$HOME"` |
| Play or pause music | `playerctl play-pause` |
| Mute or unmute your microphone | `wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle` |

Each command needs its corresponding tool installed on your PC.

![OpenDeck editor on first launch](preview.png)

## Connect your phone

The [Android APK](OpenDeck.apk) is included in the repository. If you already use OpenDeck, update the phone app as well as the desktop editor to see the new glyphs. Open **OpenDeck** from your application menu or run `~/.local/bin/opendeck`.

1. On Android 8 or later, enable Developer options by tapping Build number seven times. Enable USB debugging in Developer options.
2. Connect one unlocked phone with a USB data cable. Approve USB debugging only for your own computer.
3. Click **Install APK** on the desktop and approve installation on the phone if Android asks. If you have already installed OpenDeck.apk, click **Connect USB** instead.
4. Keep the desktop app running. Closing the editor hides it in the system tray and keeps USB connected. Click its tray icon or launch OpenDeck again to show it. Choose **Quit OpenDeck** to disconnect and exit. On desktops without a tray, closing the window exits the app. To reconnect after unplugging the cable, click **Connect USB** again.

No network configuration, Wi-Fi or Android internet permission is required. The phone must be listed as `device` in `adb devices`. If it says `unauthorized`, unlock the phone and confirm the prompt. If no device appears, check the USB cable and Linux USB permissions. Some phones require a separate “Install via USB” option. You can also install the included APK manually.

OpenDeck stays in landscape and supports either horizontal orientation. Android hides the status and navigation bars at startup and after rotation. Swipe from the edge to show them temporarily.

## Canvas

The outline shows the area available to OpenDeck on the connected phone, including changes when you rotate it. Coordinates are relative to the canvas. One screen height is 1,000 units. Swipe to scroll with momentum. Scrolling stops at the outermost keys, with a 20-unit margin. If all keys fit along an axis, that axis stays still. To expand the layout, zoom out in the editor and place a key beyond the screen outline.

| Action | Desktop | Android |
| --- | --- | --- |
| Pan | Drag empty space, right-drag anywhere, scroll or Shift-scroll | Swipe in any direction |
| Return to start | Home | Touch with two fingers |
| Choose the start position | Set home | Follows the desktop |
| Zoom the editor | Ctrl-scroll or magnifying glass buttons | The phone stays at actual size |

**Add key** puts a key near the center. Double-click empty space to choose the spot. Drag the corner dot to resize a key. New keys start square. **Place in order** arranges all keys in equal squares on the home screen. **Gap** sets the spacing for the whole deck and updates rows and columns that use the previous gap. Set it to zero for touching edges. **Snap** matches edges, centers and key sizes. **Grid** shows the grid. With Auto Gap on, it keeps the 6 × 3 cells visible. With Auto Gap off, it shows 50-unit steps. Turn off **Snap** to move and resize freely in either mode. Hold Ctrl while moving or resizing to temporarily ignore snapping. Keys can touch but can't overlap. Width, height, corner radius and position also accept exact values.

New keys start with a white glyph on a dark background (`#2F2D36`). Click empty space to clear the selection. The editor starts with no key selected.

Click the glyph to browse **12,829 icons**. Exact duplicates share one entry, and you can still search by their original names. Search by name (e.g. `discord`, `github`, `nf-md-discord`) or type `serpantinum` to browse the Symbols Nerd Font collection. Use **Glyph** and **Background** to change the colors independently. Change glyph size and offsets in the inspector. **Choose image** imports a copy into the image cache. Shift-drag inside the key to position it, or use the image X/Y fields. Scale 100% fills the key, cropping where necessary. Turn on **Show glyph** for an icon over the image. Clear the label for an image-only key.

Enable **Toggle on each press** to choose a second glyph, label and command. Leave the second command blank to run the same command twice. Hold **Preview** to check the other state. **Test key** actually runs the command. For a single command, the toggle changes after a successful exit. Its indicator remembers what OpenDeck did, so changing the app outside OpenDeck can put it out of sync.

Commands run in your home directory in your default non-interactive shell with your user permissions. No terminal window opens. Programs waiting for a password or terminal input won't work. A single long-running command keeps its key busy until it exits.

The desktop saves edits immediately in `~/.config/opendeck/deck.json` (or under XDG_CONFIG_HOME). The file includes commands. Avoid embedding passwords. The phone receives only the visual layout, selected images, key IDs and state. Incoming taps select existing actions. USB debugging grants the computer broad access to your phone. Disable it when you no longer need it.

## Build and test

Run `python3 test_deck.py` for the offscreen desktop and protocol tests. To build the APK, set ANDROID_HOME to an Android SDK containing platform 35 and Build Tools 35.0.0, then run `./android/build.sh`. You also need a JDK, zip and openssl. Keep the generated signing key and its password file private. To update an existing APK in place, use the same signing key.

The icon picker includes Lucide, restored legacy Lucide icons and Symbols Nerd Font Mono 3.5.1 from Serpantinum. See the license files in assets/.

## Canvas shortcuts

Press Esc to leave a text field or cancel a drag. **Add key** adds a key with a random glyph, Ctrl+D duplicates it and Del removes it. Ctrl+C, Ctrl+X and Ctrl+V copy, cut and paste keys within OpenDeck. The system clipboard stays untouched.

Ctrl+Z undoes a layout edit. Ctrl+Y or Ctrl+Shift+Z redoes it. History keeps the last 100 edits until you quit. Undo never runs or reverses shell commands.

Enter one shell command per line in either command field. OpenDeck starts each line in a separate shell, from top to bottom. Later lines start even while earlier programs are still running. A multi-line toggle switches when all shells launch. Use && on one line to wait for success.

Put `sleep 0.5` on its own line to pause for half a second before starting the next command. Already running apps stay open. Each key has its own sequence.

**Auto Gap** aligns keys to six columns and three rows. Gap sets the outer margin. Spacing inside the frame adjusts independently in each direction. Drag a corner to span multiple cells or hold Ctrl to place a key freely.
