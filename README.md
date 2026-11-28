![SZM Library Converter — Your samples. Your instruments. Your freedom.](assets/szm-banner.svg)

# SZM Library Converter

[Español](README.es.md) · Linux · Python 3.13 · GPL-3.0-or-later

A local Linux tool for analyzing sample libraries and converting supported WAV collections and SFZ instruments to Decent Sampler presets and DSLibrary packages.

**Development status:** v1.0.0 — first stable release. All 313 automated tests passed locally and on GitHub Actions (Ubuntu 24.04). All 12 musical checks passed on the reference platform: AV Linux / Debian 13, x86_64, Python 3.13.

## Features

- Sample analysis, duplicate detection and visual MIDI mapping.
- Acoustic onset, sustain-loop and pitch analysis with manual review.
- Natural, Fast, optional Sustain and explicitly approved Tuned presets.
- Shared exported samples, integrity reports and desktop preferences.
- Local processing; no DRM bypass or promise of universal Kontakt compatibility.

## Installation and use

See [installation](docs/INSTALLATION.md) and [user guide](docs/USER_GUIDE.md). The simplified installer passed a clean-install test on the reference platform.

## License

SZM Library Converter source code is licensed under GNU GPL version 3 or (at your option) any later version (GPL-3.0-or-later). See [LICENSE](LICENSE). Third-party dependencies retain their own licenses. This grant does not cover third-party samples or artwork. Converted instruments retain the rights applicable to their contents.

See [architecture](docs/ARCHITECTURE.md), [security](docs/SECURITY.md), [third-party licenses](docs/THIRD_PARTY_LICENSES.md) and [contributing](CONTRIBUTING.md).

## Synthetic demo

Run `python scripts/generate_demo.py output/SZM-Demo` with a new destination. The 36 original calibration tones cover MIDI 60–71 in three layers (-20, 0, +20 cents). Review mapping and tuning before export.

## Quick start

On the reference Linux platform, from the project directory, run `bash scripts/install-linux.sh --install` to create or reuse the virtual environment, install locked dependencies, run tests and install the desktop launcher. This step requires network access. To launch manually, run `.venv/bin/python -m szm_converter.gui.main`.

The reference configuration passed 313 automated tests and 12 manual musical checks. Other distributions and Python versions are not yet certified. No third-party sample libraries are included.

## Project origins

SZM began with the need to use Rossignol Studio’s CHORIS on Linux without relying on Kontakt. Its goal is to help musicians work with accessible, authorized samples without modifying originals. CHORIS is not included, and universal Kontakt compatibility is not claimed.

## Screenshots

### MIDI mapping

![MIDI mapping](img/02-midi-mapping.png)

### Waveform and sustain

![Waveform and sustain](img/03-waveform.png)

### Selective tuning

![Selective tuning](img/05-tuning.png)

### Export

![Export](img/06-export.png)

Code, original graphics, screenshots and SZM-Demo are licensed under GPL-3.0-or-later.
