#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if ! /usr/bin/python3 -c 'from PySide6.QtWidgets import QApplication; from PySide6.QtSvg import QSvgRenderer' 2>/dev/null || ! command -v adb >/dev/null; then
    echo 'Install PySide6 and adb first. On CachyOS: sudo pacman -S --needed pyside6 android-tools' >&2
    exit 1
fi
root="$HOME/.local/share/opendeck"
bin="$HOME/.local/bin/opendeck"
desktop="$HOME/.local/share/applications/opendeck.desktop"
if [[ -f "$bin" || -L "$bin" ]] && ! grep -q '^# OpenDeck launcher$' "$bin"; then
    echo "Another program already uses $bin" >&2
    exit 1
fi
mkdir -p "$root/assets" "$(dirname "$bin")" "$(dirname "$desktop")"
install -m644 core.py opendeck.py icon.svg OpenDeck.apk "$root/"
install -m644 assets/{lucide.ttf,codepoints.json,LUCIDE-LICENSE.txt} "$root/assets/"
cat > "$bin" <<'LAUNCH'
#!/bin/sh
# OpenDeck launcher
exec /usr/bin/python3 "$HOME/.local/share/opendeck/opendeck.py" "$@"
LAUNCH
chmod +x "$bin"
cat > "$desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=OpenDeck
Comment=Edit a USB control deck for Android
Exec="$bin"
Icon=$root/icon.svg
Terminal=false
Categories=Utility;
StartupNotify=false
ENTRY
echo "OpenDeck installed. Open it from your application menu or run $bin"
