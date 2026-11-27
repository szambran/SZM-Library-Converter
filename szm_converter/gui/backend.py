"""GUI bridge to the existing SZM analysis engines."""

from pathlib import Path

from ..analyzer import analyze_library
from ..sfz import import_sfz


def analyze_source(source, mode):

    source = Path(source)

    if mode == 0:

        report = analyze_library(source)

        return {
            "mode": "audio",
            "source": str(source),
            "report": report
        }

    if mode == 1:

        report = import_sfz(source)

        return {
            "mode": "sfz",
            "source": str(source),
            "report": report
        }

    raise ValueError("Unsupported conversion mode")
