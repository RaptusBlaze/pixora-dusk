#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
icon_root=$(realpath -m -- "${XDG_DATA_HOME:-$HOME/.local/share}/icons")
themes=(pixora pixora-dark pixora-accent)
restore=
gui=false
case "${1:-}" in
    --gui-copy)
        [[ $# == 2 ]] || exit 1
        gui=true
        ;;
    --restore)
        restore=${2:-}
        restore=${restore%/}
        if [[ $# != 2 || ! ${restore##*/} =~ ^\.pixora-backup\.[a-zA-Z0-9]{8}$ ]]; then
            printf 'Usage: %s --restore BACKUP_DIRECTORY\n' "$0" >&2
            exit 1
        fi
        if [[ "$restore" != "$icon_root/${restore##*/}" || -L "$restore" ||
              ! -f "$restore/contents" || -L "$restore/contents" ]]; then
            printf 'Invalid backup: %s\n' "$2" >&2
            exit 1
        fi
        ;;
    "")
        [[ $# == 0 ]] || exit 1
        ;;
    *)
        printf 'Usage: %s [--restore BACKUP_DIRECTORY]\n' "$0" >&2
        exit 1
        ;;
esac

exists() { [[ -e "$1" || -L "$1" ]]; }
previous=()
incoming=()
for theme in "${themes[@]}"; do
    dest=$icon_root/$theme
    if [[ -z "$restore" ]]; then
        if [[ ! -f "$repo_root/$theme/index.theme" ]]; then
            printf 'Missing theme: %s\n' "$repo_root/$theme" >&2
            exit 1
        fi
        incoming+=("$theme")
    elif exists "$restore/$theme"; then
        incoming+=("$theme")
    fi
    # A checkout inside a destination would move away during the swap.
    if [[ "$repo_root/" == "$dest/"* || "$icon_root/" == "$repo_root/$theme/"* ||
          ( ! -L "$dest" && "$dest" -ef "$repo_root/$theme" ) ]]; then
        printf 'The installation directory contains the source theme: %s\n' "$dest" >&2
        exit 1
    fi
    if exists "$dest"; then
        previous+=("$theme")
    fi
done

if ! $gui; then
    printf '\nPixora Icon Theme — Installer\n'
    printf 'Variants: Pixora, Pixora Dark and Pixora Accent (KDE).\n'
    printf 'Destination: %s\n\n' "$icon_root"
fi

if $gui; then
    if [[ "$2" != "${previous[*]}" ]]; then
        printf 'Destination changed: %s\n' "$icon_root" >&2
        exit 1
    fi
    choice=2
elif [[ -n "$restore" ]]; then
    if [[ ${#incoming[@]} == 0 || "$(<"$restore/contents")" != "${incoming[*]}" ]]; then
        printf 'Incomplete backup: %s\n' "$restore" >&2
        exit 1
    fi
    printf 'Restore the previous set (%s) from %s.\n' "${incoming[*]}" "$restore"
    printf 'The current set will be backed up first.\n'
    read -r -p 'Restore? [y/N] ' confirm
    [[ "${confirm,,}" == y ]] || exit 0
else
    if (( ${#previous[@]} )); then
        read -r -p 'Back up and replace the existing Pixora installations? [Y/n] ' confirm
        if [[ -n "$confirm" && "${confirm,,}" != y ]]; then
            printf 'Installation cancelled.\n'
            exit 0
        fi
    fi
    printf '1: Symbolic links — keep the source directory in place.\n'
    printf '2: Local copy — you can remove the source directory afterwards.\n'
    read -r -p 'Choose [1/2], or any other key to cancel: ' choice
    case "$choice" in
        1) printf '\nKeep this directory in place: %s\n' "$repo_root" ;;
        2) printf '\nRe-run this installer to refresh local copies.\n' ;;
        *) printf 'Installation cancelled.\n'; exit 1 ;;
    esac
    read -r -p 'Press Enter to continue...' _
fi

mkdir -p -- "$icon_root"
stage=$(mktemp -d "$icon_root/.pixora-install.XXXXXXXX")
backup=
swapping=false
cleanup() {
    local status=$? theme
    trap - EXIT INT TERM HUP
    if $swapping; then
        # A missing staged entry has already been moved into place.
        for theme in "${incoming[@]}"; do
            if ! exists "$stage/$theme" && exists "$icon_root/$theme"; then
                mv -T -- "$icon_root/$theme" "$stage/$theme" || status=1
            fi
        done
        if [[ -n "$backup" ]]; then
            for theme in "${previous[@]}"; do
                if exists "$backup/$theme"; then
                    if exists "$icon_root/$theme" || ! mv -T -- "$backup/$theme" "$icon_root/$theme"; then
                        printf 'Restore manually from %s\n' "$backup/$theme" >&2
                        status=1
                    fi
                fi
            done
            rmdir -- "$backup" 2>/dev/null || true
        fi
    fi
    rm -rf -- "$stage"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP

for theme in "${incoming[@]}"; do
    if [[ -n "$restore" ]]; then
        cp -a -- "$restore/$theme" "$stage/$theme"
    elif [[ "$choice" == 1 ]]; then
        ln -s -- "$repo_root/$theme" "$stage/$theme"
    else
        cp -a -- "$repo_root/$theme" "$stage/$theme"
    fi
done
# Rename within the same filesystem. Never delete an existing theme.
swapping=true
if (( ${#previous[@]} )); then
    printf '%s\n' "${previous[*]}" > "$stage/contents"
    backup=$(mktemp -d "$icon_root/.pixora-backup.XXXXXXXX")
    for theme in "${previous[@]}"; do
        mv -T -- "$icon_root/$theme" "$backup/$theme"
    done
fi
for theme in "${incoming[@]}"; do
    if exists "$icon_root/$theme"; then
        printf 'Destination changed: %s\n' "$icon_root/$theme" >&2
        exit 1
    fi
    mv -T -- "$stage/$theme" "$icon_root/$theme"
done
if [[ -n "$backup" ]]; then
    mv -T -- "$stage/contents" "$backup/contents"
fi
swapping=false

if [[ -n "$backup" ]]; then
    printf '\nBackup: %s\nUndo: %q --restore %q\n' "$backup" "$repo_root/scripts/install.sh" "$backup"
fi
if $gui; then
    exit 0
elif [[ -n "$restore" ]]; then
    printf '\nRestored the previous Pixora installation.\n'
else
    printf '\nInstalled all three variants in %s\n' "$icon_root"
    printf 'Select Pixora or Pixora Dark in your desktop icon settings.\n'
    printf 'For accent-colored folders in KDE Plasma, choose Pixora Accent in System Settings → Colors & Themes → Icons.\n'
fi
