#!/usr/bin/env bash
# Select the shell for KDE's logout prompt only. Never replace another override.
set -euo pipefail
cd "$(dirname "$0")/../kde"
data=${XDG_DATA_HOME:-"$HOME/.local/share"}
service=dbus-1/services/org.kde.LogoutPrompt.service
dest="$data/$service"
matches_pixora() {
    [[ -f "$dest" && ! -L "$dest" ]] && cmp -s "$service" "$dest"
}
if [[ -e "$dest" || -L "$dest" ]] && ! matches_pixora; then
    echo "Existing logout service differs from Pixora. Left unchanged: $dest" >&2
    exit 1
fi
case "${1:---enable}" in
    --enable)
        native=/usr/share/plasma/shells/org.kde.plasma.desktop/contents/logout
        if ! grep -qxF 'Exec=/usr/lib/ksmserver-logout-greeter' "/usr/share/$service" ||
           [[ ! -x /usr/lib/ksmserver-logout-greeter ]] ||
           ! grep -q 'LogoutControls' "$native/Logout.qml" ||
           ! grep -q 'objectName: "cancelButton"' "$native/LogoutControls.qml"; then
            echo "This Plasma installation does not match the supported logout layout." >&2
            exit 1
        fi
        for package in plasma/shells/org.pixora.dusk plasma/wallpapers/org.pixora.twilight; do
            diff -qr --no-dereference "$package" "$data/$package" || {
                echo "Install the matching Pixora package first: $package" >&2
                exit 1
            }
        done
        if [[ ! -e "$dest" ]]; then
            mkdir -p "$(dirname "$dest")"
            cp -nT "$service" "$dest"
        fi
        matches_pixora
        ;;
    --disable)
        if [[ -f "$dest" ]]; then unlink "$dest"; fi
        ;;
    *) echo "Usage: $0 [--enable|--disable]" >&2; exit 2 ;;
esac
