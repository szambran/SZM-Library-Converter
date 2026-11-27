#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ "${1:-}" != "--install" || "$#" != 1 ]]; then
    echo "Usage: bash scripts/install-linux.sh --install"
    echo "Creates/reuses .venv, downloads locked dependencies, tests, installs user launcher."
    exit 0
fi
if [[ "$EUID" == 0 ]]; then echo "Run as a normal user, not root" >&2; exit 1; fi
if [[ -L .venv ]]; then echo "Refusing symlink .venv" >&2; exit 1; fi
if [[ ! -e .venv ]]; then
    "${PYTHON:-python3}" -m venv .venv
fi
P="$ROOT/.venv/bin/python"
"$P" -c 'import sys; assert sys.version_info[:2] == (3,13), "Reference lock requires Python 3.13"'
"$P" -m pip install -r requirements-gui-lock.txt
"$P" -m pip check
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 "$P" -m unittest discover -s tests -q
bash scripts/install-desktop.sh
