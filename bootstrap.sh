#!/bin/sh
# PipeCut bootstrap for macOS and Linux.
#
# Finds Python 3.11+ and runs bootstrap/pipecut_bootstrap.py with the same arguments.
# This script itself installs nothing, never uses sudo, changes no PATH or permission
# and downloads nothing.
#
#   sh bootstrap.sh --dry-run
#   sh bootstrap.sh doctor
#   sh bootstrap.sh                 # shows the plan and asks before installing
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
core="$here/bootstrap/pipecut_bootstrap.py"

for candidate in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c 'import sys; sys.exit(0 if sys.version_info[:2] >= (3, 11) else 1)' >/dev/null 2>&1; then
            exec "$candidate" "$core" "$@"
        fi
    fi
done

echo "Python 3.11 or newer was not found."
echo "Install it from https://www.python.org/downloads/ or your system's package manager"
echo "(you run that command yourself; this script never uses sudo), then run this script again."
echo "Nothing was changed."
exit 2
