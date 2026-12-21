#!/usr/bin/env bash
# Link the checkout's manager into the current user's application menu.
set -euo pipefail
cd "$(dirname "$0")/.."
# The manager checks its GUI dependencies when the menu entry is opened.
exec python3 -B scripts/pixora_packages.py --launcher
