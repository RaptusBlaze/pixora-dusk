#!/usr/bin/env bash
# Use the same backup, staging and rollback path as the terminal installer.
set -eu
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "${LANGUAGE:-${LC_ALL:-${LANG:-}}}" in
    de*) de=true ;;
    *) de=false ;;
esac
say() { if $de; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
if command -v kdialog >/dev/null; then
    ui=kdialog
elif command -v zenity >/dev/null; then
    ui=zenity
else
    msg=$(say 'Zum grafischen Installieren wird KDialog oder Zenity benötigt. Im Terminal ./scripts/install.sh starten.' 'Install KDialog or Zenity for graphical setup, or run ./scripts/install.sh in a terminal.')
    printf '%s\n' "$msg" >&2
    if command -v notify-send >/dev/null; then notify-send Pixora "$msg"; fi
    exit 1
fi

dialog() {
    if [[ $ui == kdialog ]]; then
        local mode=$1
        [[ $mode != info ]] || mode=msgbox
        [[ $mode != question ]] || mode=yesno
        kdialog --title 'Pixora Icons' "--$mode" "$2"
    else
        zenity --title='Pixora Icons' --no-markup "--$1" --text="$2"
    fi
}

root=$(realpath -m -- "${XDG_DATA_HOME:-$HOME/.local/share}/icons")
found=()
for theme in pixora pixora-dark pixora-accent; do
    if [[ -e "$root/$theme" || -L "$root/$theme" ]]; then found+=("$theme"); fi
done
message=$(say 'Pixora, Pixora Dark und Pixora Accent für dieses Konto installieren?' 'Install Pixora, Pixora Dark and Pixora Accent for this account?')
if (( ${#found[@]} )); then
    message+=$'\n\n'$(say 'Folgende Ordner oder Links werden gesichert und ersetzt, einschließlich lokaler Anpassungen.' 'The following folders or links will be backed up and replaced, including local customizations.')
    message+=$'\n'"${found[*]}"
fi
dialog question "$message"$'\n\n'"$root" || exit 0

if ! result=$(./scripts/install.sh --gui-copy "${found[*]}" 2>&1); then
    dialog error "$result"
    exit 1
fi
message=$(say 'Installiert. Wähle die Symbole in den Systemeinstellungen aus.' 'Installed. Select the theme in your desktop icon settings.')
if [[ -n $result ]]; then
    message+=$'\n\n'$(say 'Sicherung und Befehl zum Wiederherstellen' 'Backup and restore command')$'\n'"$result"
fi
if command -v kcmshell6 >/dev/null; then
    dialog question "$message"$'\n\n'"$(say 'Symboleinstellungen öffnen?' 'Open icon settings?')" || exit 0
    exec kcmshell6 kcm_icons
fi
dialog info "$message"
