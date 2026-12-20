#!/usr/bin/env bash
# Opt in to the Pixora application style independently of Plasma's Breeze fallback.
set -euo pipefail
cd "$(dirname "$0")/../kde"
dir=${XDG_CONFIG_HOME:-$HOME/.config}/Kvantum
theme=PixoraDusk
if ! command -v kvantummanager >/dev/null; then
    echo "Install Kvantum for Qt 6 first." >&2
    exit 1
fi
if [[ -L "$dir/$theme" ]] || { [[ -e "$dir/$theme" ]] && ! diff -qr --no-dereference "Kvantum/$theme" "$dir/$theme"; }; then
    echo "Review the existing Kvantum theme at $dir/$theme before replacing it." >&2
    exit 1
fi
mkdir -p "$dir"
if [[ ! -e "$dir/$theme" ]]; then
    cp -aT "Kvantum/$theme" "$dir/$theme"
fi
kwriteconfig6 --file "$dir/kvantum.kvconfig" --group General --key theme "$theme"
kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum
echo "Pixora Dusk is selected for new Qt Widgets applications."
