"""
SZM Library Converter
Associated sample metadata discovery.
"""

from collections import Counter
from pathlib import Path


def match_ndx(samples, instruments):
    ndx_names = Counter(
        Path(item["file"]).stem
        for item in instruments
        if item["extension"].lower() == ".ndx"
    )

    sample_names = Counter(
        Path(item["file"]).stem
        for item in samples
    )

    for sample in samples:
        stem = Path(sample["file"]).stem

        if not ndx_names:
            status = "not_available"

        elif ndx_names[stem] == 0:
            status = "unmatched"

        elif ndx_names[stem] == 1 and sample_names[stem] == 1:
            status = "matched"

        else:
            status = "ambiguous"

        sample["ndx_status"] = status

    return dict(Counter(
        sample["ndx_status"] for sample in samples
    ))
