#!/usr/bin/env bash
# Sourced by install.sh. Only the package manager runs with elevated privileges.
has_qt() {
    [[ -x "$1" ]] && "$1" -c 'from PySide6.QtWidgets import QApplication; from PySide6.QtSvg import QSvgRenderer; from PySide6.QtNetwork import QLocalServer' >/dev/null 2>&1
}

install_dependencies() {
    local python=/usr/bin/python3
    local isolated="$root/venv/bin/python"
    local -a packages=()
    local need_qt=1 need_adb=1
    if has_qt "$python"; then
        need_qt=0
    elif has_qt "$isolated"; then
        need_qt=0
        python="$isolated"
    fi
    if command -v adb >/dev/null; then need_adb=0; fi
    if ((need_qt || need_adb)); then
        source /etc/os-release
        case " $ID ${ID_LIKE:-} " in
            *" arch "*|*" cachyos "*|*" manjaro "*)
                if ((need_qt)); then packages+=(python pyside6); fi
                if ((need_adb)); then packages+=(android-tools); fi
                sudo pacman -S --needed "${packages[@]}"
                ;;
            *" debian "*|*" ubuntu "*)
                sudo apt-get update
                if ((need_adb)); then packages+=(adb); fi
                if ((need_qt)); then
                    packages+=(python3)
                    if apt-cache show python3-pyside6.qtsvg >/dev/null 2>&1; then
                        packages+=(python3-pyside6.qtwidgets python3-pyside6.qtsvg python3-pyside6.qtnetwork qt6-wayland)
                    else
                        packages+=(python3-venv libgl1 libegl1 libdbus-1-3 libxkbcommon-x11-0
                            libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0
                            libxcb-randr0 libxcb-render-util0 libwayland-client0 libwayland-cursor0 libwayland-egl1)
                    fi
                fi
                sudo apt-get install "${packages[@]}"
                ;;
            *" fedora "*)
                if ((need_qt)); then packages+=(python3 python3-pyside6 qt6-qtwayland); fi
                if ((need_adb)); then packages+=(android-tools); fi
                sudo dnf install "${packages[@]}"
                ;;
            *)
                echo "Install Python 3, PySide6 and adb for $ID, then rerun ./install.sh" >&2
                return 1
                ;;
        esac
    fi
    if ! has_qt "$python"; then
        echo 'Installing Qt for OpenDeck in a private Python environment'
        /usr/bin/python3 -m venv "$root/venv"
        python="$isolated"
        "$python" -m pip install --only-binary=:all: 'PySide6-Essentials>=6.5,<7'
    fi
    has_qt "$python" || { echo 'OpenDeck cannot import PySide6' >&2; return 1; }
    adb version >/dev/null || { echo 'adb is unavailable' >&2; return 1; }
    deck_python="$python"
}
