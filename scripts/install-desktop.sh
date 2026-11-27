#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

PYTHON="$ROOT/.venv/bin/python"
ICON="$ROOT/assets/szm-library-converter.svg"

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor/scalable/apps"

APP_FILE="$APP_DIR/szm-library-converter.desktop"
ICON_FILE="$ICON_DIR/szm-library-converter.svg"

if [[ ! -x "$PYTHON" ]]; then
    echo "Error: Python virtual environment not found."
    exit 1
fi

if [[ ! -f "$ICON" ]]; then
    echo "Error: Application icon not found."
    exit 1
fi

mkdir -p "$APP_DIR" "$ICON_DIR"

"$PYTHON" - "$ROOT" "$APP_FILE" <<'PYTHON'
import sys
from pathlib import Path

root = Path(sys.argv[1])
target = Path(sys.argv[2])

def quote(value):
    value = str(value).replace("\\", "\\\\")
    for char in ('"', '`', '$'):
        value = value.replace(char, "\\" + char)
    return '"' + value.replace("%", "%%") + '"'

command = quote(root / ".venv/bin/python")

content = (
    "[Desktop Entry]\n"
    "Type=Application\n"
    "Name=SZM Library Converter\n"
    "Comment=Audio sample library converter\n"
    f"Exec=env OPENBLAS_NUM_THREADS=1 {command} "
    "-m szm_converter.gui.main\n"
    f"Path={str(root).replace(chr(92), chr(92)*2)}\n"
    "Icon=szm-library-converter\n"
    "Terminal=false\n"
    "Categories=AudioVideo;Audio;\n"
    "StartupNotify=true\n"
)

target.write_text(content, encoding="utf-8")
PYTHON

install -m 644 "$ICON" "$ICON_FILE"

if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$APP_DIR"
fi

echo "SZM Library Converter launcher installed."
echo "Desktop entry: $APP_FILE"
echo "Icon: $ICON_FILE"
