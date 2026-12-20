#!/usr/bin/env bash
# Install just the Plasma appearance packages. Keep existing icon overrides.
set -euo pipefail
cd "$(dirname "$0")/../kde"
data=${XDG_DATA_HOME:-"$HOME/.local/share"}
cursor="$HOME/.icons/PixoraDusk"
if [[ -e "$cursor" || -L "$cursor" ]] && [[ ! "$cursor" -ef "$data/icons/PixoraDusk" ]]; then
    printf 'Conflicting cursor at %s\n' "$cursor" >&2
    exit 1
fi
packages=(
    aurorae/themes/Pixora
    color-schemes/PixoraDusk.colors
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
    plasma/shells/org.pixora.dusk
    plasma/desktoptheme/pixora-dusk
    plasma/look-and-feel/org.pixora.dusk
    wallpapers/PixoraDusk
    wallpapers/PixoraDuskPortrait
    wallpapers/PixoraDuskPanoramaLeft
    wallpapers/PixoraDuskPanoramaRight
)
for package in "${packages[@]}"; do
    dest="$data/$package"
    if [[ -L "$dest" ]] || { [[ -e "$dest" ]] && ! diff -qr --no-dereference "$package" "$dest"; }; then
        printf 'Conflicting package at %s\n' "$dest" >&2
        exit 1
    fi
done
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
