#!/usr/bin/env bash
# Render fixtures only. Never connect the sample notification service to the desktop.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp"/{output,config,runtime,data/icons}
chmod 700 "$tmp/runtime"
ln -s "$root/kde/plasma" "$tmp/data/plasma"
ln -s "$root/kde/color-schemes" "$tmp/data/color-schemes"
for theme in pixora pixora-dark; do ln -s "$root/$theme" "$tmp/data/icons/$theme"; done
cp kde/color-schemes/PixoraDusk.colors "$tmp/config/kdeglobals"
printf '\n[Icons]\nTheme=pixora-dark\n' >> "$tmp/config/kdeglobals"
printf '[Theme]\nname=pixora-dusk\n' > "$tmp/config/plasmarc"
# No D-Bus service activation in this private session.
cat > "$tmp/bus.conf" <<'BUS'
<busconfig>
  <type>session</type>
  <listen>unix:tmpdir=/tmp</listen>
  <policy context="default">
    <allow send_destination="*"/>
    <allow receive_sender="*"/>
    <allow own="*"/>
  </policy>
</busconfig>
BUS

python3 -I scripts/install-login.py --stage "$tmp/login" --pixel-font
cd scripts/previews
kf_include=$(pkg-config --variable=prefix Qt6Core)/include/KF6
"${CXX:-c++}" -std=c++17 -fPIC -I"$kf_include/KI18n" -I"$kf_include/KI18nQml" \
    render.cpp -o "$tmp/render" $(pkg-config --cflags --libs Qt6Quick Qt6Widgets) -lKF6I18nQml
export XDG_RUNTIME_DIR="$tmp/runtime" XDG_CONFIG_HOME="$tmp/config" XDG_CACHE_HOME="$tmp/cache"
export XDG_DATA_HOME="$tmp/data" HOME="$tmp" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
export DBUS_SYSTEM_BUS_ADDRESS="unix:path=$tmp/no-system-bus"
unset SESSION_MANAGER
if locale -a | grep -Eix "de_DE.utf-?8" >/dev/null; then export LC_ALL=de_DE.UTF-8; fi
export QT_QPA_PLATFORMTHEME=kde KIRIGAMI_PLATFORM=Plasma QT_FORCE_STDERR_LOGGING=1
unset QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS QT_FONT_DPI DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS QT_STYLE_OVERRIDE
# Desktop embeds the transfer popup, so render that first.
for scene in Controls Popups Notification Transfer Switcher Volume Lock Logout Desktop Login Daycycle Splash Runner Konsole; do
    echo "Rendering $scene"
    (
        if [[ "$scene" == Lock ]]; then
            export XDG_CONFIG_HOME="$tmp/lock-config"
            cp -r "$tmp/config" "$XDG_CONFIG_HOME"
            # Only the fixture pins a font. The real wallpaper follows KDE's fixed-width setting.
            kwriteconfig6 --file kdeglobals --group General --key fixed 'DepartureMono Nerd Font,10,-1,5,400,0,0,0,0,0'
        elif [[ "$scene" == Login ]]; then
            export HOME="$tmp/login/home"
            export XDG_DATA_HOME="$HOME/.local/share" XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
        fi
        timeout -k 2 15 dbus-run-session --config-file="$tmp/bus.conf" -- \
            "$tmp/render" "$scene" "$tmp/output"
    ) > "$tmp/log" 2>&1 || { cat "$tmp/log" >&2; exit 1; }
    if grep -E 'TypeError|ReferenceError|Unable to assign|Cannot open|No such file or directory.*svg|Error decoding|failed to load component' "$tmp/log"; then
        exit 1
    fi
done
if python3 -c 'import PySide6.QtQuickWidgets' 2>/dev/null; then
    echo "Rendering Manager"
    timeout -k 2 20 dbus-run-session --config-file="$tmp/bus.conf" -- \
        python3 -B "$root/scripts/theme-manager.py" --preview "$tmp/output/manager.png"
    timeout -k 2 20 dbus-run-session --config-file="$tmp/bus.conf" -- \
        python3 -B "$root/scripts/theme-manager.py" --preview-setup "$tmp/output/setup.png"
else
    echo "Skipping Manager (requires PySide6)" >&2
fi
cp "$tmp/output/"*.png "$root/kde/"
python3 "$root/scripts/update-readme.py" --kde-only
