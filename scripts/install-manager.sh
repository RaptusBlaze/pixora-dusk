#!/usr/bin/env bash
# Link the checkout's manager into the current user's application menu.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -c 'import PySide6.QtQuickWidgets'
exec python3 -B scripts/pixora_packages.py --launcher
