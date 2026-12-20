#!/usr/bin/env bash
# Link the checkout's manager into the current user's application menu.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -c 'import PySide6.QtQuickWidgets'
dir=${XDG_DATA_HOME:-$HOME/.local/share}/applications
mkdir -p "$dir"
file="$dir/org.pixora.ThemeManager.desktop"
tmp=$(mktemp "$dir/.pixora-XXXXXX")
trap 'rm -f "$tmp"' EXIT
cat > "$tmp" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Pixora Theme Manager
Comment=Manage Pixora desktop settings
Comment[de]=Pixora-Design und Hintergrund einrichten
Exec=python3 -B "$PWD/scripts/theme-manager.py"
Icon=$PWD/kde/plasma/look-and-feel/org.pixora.dusk/contents/splash/mark.svg
Categories=Settings;DesktopSettings;
Terminal=false
DESKTOP
if [[ -L "$file" ]] || { [[ -e "$file" ]] && ! cmp -s "$file" "$tmp"; }; then
    echo "Existing launcher differs: $file" >&2
    exit 1
fi
install -m644 "$tmp" "$file"
