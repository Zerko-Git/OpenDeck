#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if (( EUID == 0 )); then echo 'Run as your desktop user, without sudo' >&2; exit 1; fi
source ./deps.sh
root="$HOME/.local/share/opendeck"
bin="$HOME/.local/bin/opendeck"
desktop="$HOME/.local/share/applications/opendeck.desktop"
if [[ -f "$bin" || -L "$bin" ]] && ! grep -q '^# OpenDeck launcher$' "$bin"; then
    echo "Another program already uses $bin" >&2
    exit 1
fi
install_dependencies
mkdir -p "$root/assets" "$(dirname "$bin")" "$(dirname "$desktop")"
install -m644 core.py opendeck.py icon.svg OpenDeck.apk "$root/"
install -m644 assets/{lucide.ttf,symbols.ttf,codepoints.json,serpantinum.json,aliases.json} assets/*LICENSE.txt "$root/assets/"
cat > "$bin" <<'LAUNCH'
#!/bin/sh
# OpenDeck launcher
root="$HOME/.local/share/opendeck"
python=/usr/bin/python3
if [ -f "$root/use-venv" ]; then python="$root/venv/bin/python"; fi
exec "$python" "$root/opendeck.py" "$@"
LAUNCH
if [[ "$deck_python" == /usr/bin/python3 ]]; then
    rm -f "$root/use-venv"
else
    touch "$root/use-venv"
fi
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
