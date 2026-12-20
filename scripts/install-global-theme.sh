#!/usr/bin/env bash
# The manager and command line share the same package and backup rules.
set -eu
exec python3 -B "$(dirname "$0")/pixora_packages.py" "$@"
