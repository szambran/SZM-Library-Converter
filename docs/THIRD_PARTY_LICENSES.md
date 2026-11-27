# Third-party dependencies

Reference environment: Python 3.13.5, Linux x86_64. This is an inventory of installed metadata, not a legal clearance or a replacement for upstream license texts. Dependencies are installed separately by pip; do not redistribute wheels or bundled native libraries without reviewing their notices and source obligations. Qt metadata lacks license-file entries in this inventory; inspect actual upstream distributions.

| Package | Version | Declared license |
|---|---|---|
| certifi | 2026.11.20 | MPL-2.0 |
| cffi | 2.1.1 | MIT-0 |
| charset-normalizer | 3.5.3 | MIT |
| cloudpickle | 3.1.3 | BSD-3-Clause |
| decorator | 5.3.2 | BSD-2-Clause |
| idna | 3.20 | BSD-3-Clause |
| joblib | 1.6.0 | BSD-3-Clause |
| lazy-loader | 0.6 | BSD-3-Clause |
| librosa | 1.0.1 | ISC |
| llvmlite | 0.50.0 | BSD-2-Clause AND Apache-2.0 WITH LLVM-exception |
| msgpack | 1.2.4 | Apache-2.0 |
| narwhals | 2.29.0 | MIT |
| numba | 0.68.1 | BSD |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pip | 26.3 | MIT |
| platformdirs | 4.14.8 | MIT |
| pooch | 1.9.0 | BSD-3-Clause |
| pycparser | 3.12 | BSD-3-Clause |
| PySide6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| PySide6_Addons | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| PySide6_Essentials | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| PySide6_Pdf | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| PySide6_WebEngine | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| requests | 2.34.2 | Apache-2.0 |
| scikit-learn | 1.9.1 | BSD-3-Clause |
| scipy | 1.18.1 | BSD-3-Clause; bundled native components have additional terms |
| shiboken6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| soundfile | 0.14.0 | BSD 3-Clause License |
| soxr | 1.1.0 | LGPL-2.1-or-later |
| threadpoolctl | 3.8.0 | BSD-3-Clause |
| typing_extensions | 4.16.0 | PSF-2.0 |
| urllib3 | 2.8.0 | MIT |

Batch 04: the minimal lock excludes the PySide6 metapackage, Addons, PDF and WebEngine. The table above records the historical full environment; Essentials and Shiboken remain required.

## Current distribution policy

Use requirements-gui-lock.txt for the current minimal reference environment. The historical table above is not a list of bundled software. Publish source and dependency specifications only; do not include virtual environments or dependency wheels.
