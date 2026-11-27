# Contributing

Use a separate branch, keep changes focused, and explain behavior changes and tests. Contributions must be authorized for distribution under GPL-3.0-or-later. Do not submit third-party samples, proprietary instruments, private paths, credentials or uncleared artwork. Use synthetic fixtures. Run the full test suite and `git diff --check` before proposing changes. Do not change original samples or weaken explicit tuning approvals. Report security issues without including private library contents.

## Local checks

Activate the project virtual environment and run `QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -q` followed by `git diff --check`. Include reproduction steps, expected behavior and actual behavior. Never attach private sample libraries or unredacted reports.
