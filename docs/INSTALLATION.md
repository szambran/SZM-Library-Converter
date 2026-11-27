# Installation

Reference: AV Linux / Debian 13 x86_64, Python 3.13.5. Other platforms and Python versions are not yet validated. Python with venv support, Bash, pip and a working Qt desktop are required. Internet access is needed to download dependencies unless they are cached locally.

From the repository root, the candidate installer is `bash scripts/install-linux.sh --install`. It creates or reuses `.venv`, installs locked dependencies, runs tests and installs a per-user launcher. Do not run as root. A clean installation remains to be validated; use a separate checkout for testing.

Manual installation in a fresh checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-gui-lock.txt
python -m pip check
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -q
OPENBLAS_NUM_THREADS=1 python -m szm_converter.gui.main
```

Install/remove the desktop launcher with `bash scripts/install-desktop.sh` / `bash scripts/uninstall-desktop.sh`. Removing the launcher does not remove libraries or preferences. The checkout must remain in place for the launcher to work. Decent Sampler is separate software.

Batch 04 validated an Essentials-only installation in an isolated checkout on the reference machine. Existing development environments may retain extra Qt packages; a fresh installation uses the minimal lock.
