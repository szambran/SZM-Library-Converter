"""
SZM Library Converter
Library acoustic scanner v0.1.2.
"""

import argparse
from collections import Counter
from pathlib import Path

from .analyzer import analyze_library, save_reports
from .pitch import analyze_pitch


VERSION = "0.1.2"


def scan_library(
    source, layer=None, limit=None, progress=None
):
    """Analyze acoustic pitch without writing reports."""

    source = Path(source).expanduser().resolve()

    if layer not in (None, "low", "medium", "high"):
        raise ValueError("Invalid layer")

    if limit is not None and limit < 1:
        raise ValueError("Limit must be positive")

    report = analyze_library(source)

    samples = report["samples"]

    if layer:
        samples = [
            s for s in samples
            if s["layer_candidate"] == layer
        ]

    samples.sort(
        key=lambda s: (
            s["sequence_index"] is None,
            s["sequence_index"] or 0,
            s["file"]
        )
    )

    if limit:
        samples = samples[:limit]

    for i, sample in enumerate(samples, 1):
        path = source / sample["file"]
        result = analyze_pitch(path)
        sample.update(result)

        midi = result["acoustic_midi"]
        named_midi = sample["midi_candidate"]
        pitch_class = sample["pitch_class"]

        sample["pitch_class_agreement"] = (
            midi % 12 == pitch_class
            if midi is not None and pitch_class is not None
            else None
        )

        sample["filename_midi_difference"] = (
            midi - named_midi
            if midi is not None and named_midi is not None
            else None
        )

        if progress is not None:
            progress(i, len(samples), sample)

    stable = [
        s for s in samples
        if s["pitch_status"] == "stable_candidate"
    ]

    notes = sorted({
        s["acoustic_midi"] for s in stable
    })

    report["pitch_scanner_version"] = VERSION
    report["samples"] = samples

    report["pitch_summary"] = {
        "analyzed_samples": len(samples),
        "pitch_status": dict(Counter(
            s["pitch_status"] for s in samples
        )),
        "stable_candidates": len(stable),
        "unique_acoustic_notes": notes,
        "acoustic_note_count": len(notes),
        "acoustic_midi_min": min(notes) if notes else None,
        "acoustic_midi_max": max(notes) if notes else None,
        "pitch_class_agreements": sum(
            s["pitch_class_agreement"] is True
            for s in stable
        ),
        "pitch_class_disagreements": sum(
            s["pitch_class_agreement"] is False
            for s in stable
        ),
        "filename_midi_differences": dict(Counter(
            str(s["filename_midi_difference"])
            for s in stable
            if s["filename_midi_difference"] is not None
        ))
    }

    return report


def print_progress(i, total, sample):
    print(
        f"{i:3}/{total:3} | "
        f"{sample['file']:30} | "
        f"{str(sample['acoustic_note']):5} | "
        f"MIDI {str(sample['acoustic_midi']):4} | "
        f"{str(sample['tuning_cents']):7} ct | "
        f"{sample['pitch_status']}",
        flush=True
    )


def main():
    parser = argparse.ArgumentParser(
        description="SZM Acoustic Library Scanner"
    )

    parser.add_argument("source")

    parser.add_argument(
        "--report",
        default="reports/pitch-latest"
    )

    parser.add_argument(
        "--layer",
        choices=["low", "medium", "high"]
    )

    parser.add_argument(
        "--limit",
        type=int
    )

    args = parser.parse_args()

    source = Path(args.source).expanduser().resolve()
    destination = Path(args.report).expanduser().resolve()

    if destination == source or source in destination.parents:
        parser.error("Reports must be outside source library.")

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive.")

    print()
    print("SZM ACOUSTIC SCANNER", VERSION)
    print("=" * 90)

    report = scan_library(
        source,
        layer=args.layer,
        limit=args.limit,
        progress=print_progress
    )

    output = save_reports(report, destination)

    print()
    print("ACOUSTIC ANALYSIS SUMMARY")
    print("=" * 60)

    for key, value in report["pitch_summary"].items():
        print(f"{key:30}: {value}")

    print()
    print("Report:", output.resolve())
    print("Source files: unchanged")


if __name__ == "__main__":
    main()
