#!/usr/bin/env bash
# Open from a file manager or run from any working directory.
set -eu
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if command -v python3 >/dev/null; then
    exec python3 -B scripts/theme-manager.py --setup
fi
message='Pixora needs Python 3.10 or later. / Pixora benötigt Python ab Version 3.10.'
printf '%s\n' "$message" >&2
if command -v kdialog >/dev/null; then kdialog --error "$message"; fi
exit 1
