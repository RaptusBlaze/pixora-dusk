#!/usr/bin/env bash
# Install just the Plasma appearance packages. Keep existing icon overrides.
set -euo pipefail
cd "$(dirname "$0")/../kde"
data=${XDG_DATA_HOME:-"$HOME/.local/share"}
cursor="$HOME/.icons/PixoraDusk"
case "${1:-}" in
    ""|--update) ;;
    *) echo "Usage: $0 [--update]" >&2; exit 2 ;;
esac
changed=()
if [[ -e "$cursor" || -L "$cursor" ]] && [[ ! "$cursor" -ef "$data/icons/PixoraDusk" ]]; then
    printf 'Conflicting cursor at %s\n' "$cursor" >&2
    exit 1
fi
packages=(
    aurorae/themes/Pixora
    color-schemes/PixoraDusk.colors
    color-schemes/PixoraEmber.colors
    color-schemes/PixoraMint.colors
    konsole/PixoraDusk.colorscheme
    konsole/PixoraDusk.profile
    icons/PixoraDusk
    kwin/effects/pixorafocus
    kwin/tabbox/org.pixora.dusk
    ksysguard/sensorfaces/org.pixora.coregrid
    ksysguard/sensorfaces/org.pixora.cpupixels
    ksysguard/sensorfaces/org.pixora.pixelring
    ksysguard/sensorfaces/org.pixora.memorygrid
    ksysguard/sensorfaces/org.pixora.network
    ksysguard/sensorfaces/org.pixora.gpu
    ksysguard/sensorfaces/org.pixora.dashboard
    plasma/plasmoids/org.pixora.gpu
    plasma/plasmoids/org.pixora.dashboard
    plasma/wallpapers/org.pixora.twilight
    plasma/wallpapers/org.pixora.daycycle
    plasma/shells/org.pixora.dusk
    plasma/desktoptheme/pixora-dusk
    plasma/look-and-feel/org.pixora.dusk
    wallpapers/PixoraDawn
    wallpapers/PixoraDusk
    wallpapers/PixoraDuskPortrait
    wallpapers/PixoraDuskPanoramaLeft
    wallpapers/PixoraDuskPanoramaRight
)
for package in "${packages[@]}"; do
    dest="$data/$package"
    if [[ ! -e "$package" || -L "$dest" ]]; then
        echo "Missing source or linked destination for $package" >&2
        exit 1
    fi
    if [[ -e "$dest" ]] && ! diff -qr --no-dereference "$package" "$dest"; then
        if [[ ${1:-} != --update ]]; then
            printf 'Conflicting package at %s\n' "$dest" >&2
            exit 1
        fi
        changed+=("$package")
    fi
done
if (( ${#changed[@]} )); then
    backup=$(mktemp -d "$data/pixora-backup-XXXXXXXX")
    printf 'Backup: %s\n' "$backup"
    for package in "${changed[@]}"; do
        dest="$data/$package"
        mkdir -p "$backup/$(dirname "$package")"
        cp -aT "$package" "$backup/next"
        mv -T "$dest" "$backup/$package"
        mv -T "$backup/next" "$dest" || { mv -T "$backup/$package" "$dest"; exit 1; }
    done
fi
for package in "${packages[@]}"; do
    dest="$data/$package"
    if [[ ! -e "$dest" ]]; then
        mkdir -p "$(dirname "$dest")"
        cp -aT "$package" "$dest"
    fi
done
# Some Xcursor search paths skip XDG_DATA_HOME.
if [[ ! -e "$cursor" ]]; then
    mkdir -p "$HOME/.icons"
    ln -sT "$data/icons/PixoraDusk" "$cursor"
fi
printf 'Pixora Dusk installed in %s\n' "$data"
