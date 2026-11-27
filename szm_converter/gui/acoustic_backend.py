"""Acoustic analysis integration for the GUI."""

from szm_converter.pitch_scan import scan_library
from szm_converter.mapping import build_mapping


def analyze_acoustic(source, policy="strict", progress=None):

    report = scan_library(
        source,
        progress=progress
    )

    mapping = build_mapping(
        report,
        policy=policy
    )

    return {
        "mode": "acoustic",
        "source": str(source),
        "report": report,
        "mapping": mapping
    }
