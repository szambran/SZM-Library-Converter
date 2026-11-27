#!/usr/bin/env bash
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"

rm -f -- \
    "$DATA_HOME/applications/szm-library-converter.desktop" \
    "$DATA_HOME/icons/hicolor/scalable/apps/szm-library-converter.svg"

if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$DATA_HOME/applications"
fi

echo "SZM Library Converter launcher removed."
echo "Project files and libraries remain untouched."
