#!/usr/bin/env bash
# Open from a file manager or run from any working directory.
set -eu
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if ! python3 -B -c 'import sys, PySide6.QtQuickWidgets; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    message='Pixora Setup needs Python 3.10 or later and PySide6 with Qt Quick Widgets.'
    case "${LANGUAGE:-${LC_ALL:-${LANG:-}}}" in
        de*) message='Pixora benötigt Python ab Version 3.10 und PySide6 mit Qt Quick Widgets.' ;;
    esac
    if command -v kdialog >/dev/null; then
        kdialog --error "$message"
    else
        printf '%s\n' "$message" >&2
    fi
    exit 1
fi
exec python3 -B scripts/theme-manager.py --setup
