"""
SZM Library Converter
Library Analyzer v0.1.0

Non-destructive sample library analysis.
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import soundfile as sf


from .naming import parse_filename
from .sidecars import match_ndx

VERSION = "0.1.1"

AUDIO_EXTENSIONS = {
    ".wav", ".wave", ".aif", ".aiff",
    ".flac", ".ogg", ".mp3"
}

INSTRUMENT_EXTENSIONS = {
    ".nki", ".nkm", ".nkx", ".nkr", ".ncw",
    ".sfz", ".sf2", ".dspreset", ".dslibrary",
    ".ndx"
}

NOTE_VALUES = {
    "C": 0, "D": 2, "E": 4, "F": 5,
    "G": 7, "A": 9, "B": 11
}

LAYER_NAMES = {
    "lo": "low",
    "low": "low",
    "soft": "low",
    "me": "medium",
    "med": "medium",
    "mid": "medium",
    "medium": "medium",
    "hi": "high",
    "high": "high",
    "hard": "high"
}


def detect_note(filename):
    """Return a candidate note using scientific notation."""
    pattern = (
        r"(?<![A-Za-z0-9])"
        r"([A-Ga-g])([#b]?)(-?\d{1,2})"
        r"(?![A-Za-z0-9])"
    )

    matches = re.findall(pattern, filename)

    if len(matches) != 1:
        return None, None

    letter, accidental, octave = matches[0]
    letter = letter.upper()
    octave = int(octave)

    semitone = NOTE_VALUES[letter]

    if accidental == "#":
        semitone += 1
    elif accidental == "b":
        semitone -= 1

    midi = 12 * (octave + 1) + semitone

    if not 0 <= midi <= 127:
        return None, None

    return f"{letter}{accidental}{octave}", midi


def detect_layer(filename):
    """Identify possible velocity layers from filename tokens."""
    tokens = re.split(r"[^a-zA-Z0-9]+", filename.lower())

    matches = {
        LAYER_NAMES[token]
        for token in tokens
        if token in LAYER_NAMES
    }

    if len(matches) == 1:
        return matches.pop()

    return None


def analyze_sample(path, source):
    """Read audio metadata without modifying the sample."""
    info = sf.info(str(path))

    naming = parse_filename(path.name)
    layer = detect_layer(path.stem)

    return {
        "file": path.relative_to(source).as_posix(),
        "format": info.format,
        "subtype": info.subtype,
        "sample_rate": info.samplerate,
        "channels": info.channels,
        "frames": info.frames,
        "duration": round(info.duration, 6),
        "size_bytes": path.stat().st_size,
        **naming,
        "layer_candidate": layer
    }


def analyze_library(source):
    source = Path(source).expanduser().resolve()

    if not source.is_dir():
        raise ValueError(f"Directory not found: {source}")

    samples = []
    instruments = []
    errors = []

    for path in sorted(source.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue

        extension = path.suffix.lower()

        if extension in AUDIO_EXTENSIONS:
            try:
                samples.append(analyze_sample(path, source))
            except Exception as exc:
                errors.append({
                    "file": path.relative_to(source).as_posix(),
                    "error": str(exc)
                })

        elif extension in INSTRUMENT_EXTENSIONS:
            instruments.append({
                "file": path.relative_to(source).as_posix(),
                "extension": extension
            })

    ndx_summary = match_ndx(samples, instruments)

    notes = sorted({
        s["midi_candidate"]
        for s in samples
        if s["midi_candidate"] is not None
    })

    durations = [s["duration"] for s in samples]

    summary = {
        "ndx_status": ndx_summary,
        "samples_with_pitch_class": sum(
            s["pitch_class"] is not None for s in samples
        ),
        "unique_sequence_indices": sorted({
            s["sequence_index"] for s in samples
            if s["sequence_index"] is not None
        }),
        "notation_types": dict(Counter(
            s["notation"] or "unknown" for s in samples
        )),
        "audio_files": len(samples) + len(errors),
        "readable_samples": len(samples),
        "unreadable_samples": len(errors),
        "instrument_files": len(instruments),
        "formats": dict(Counter(
            s["format"] for s in samples
        )),
        "subtypes": dict(Counter(
            s["subtype"] for s in samples
        )),
        "sample_rates": dict(Counter(
            str(s["sample_rate"]) for s in samples
        )),
        "channels": dict(Counter(
            str(s["channels"]) for s in samples
        )),
        "layer_candidates": dict(Counter(
            s["layer_candidate"] or "unknown"
            for s in samples
        )),
        "unique_midi_candidates": notes,
        "detected_note_count": len(notes),
        "midi_candidate_min": min(notes) if notes else None,
        "midi_candidate_max": max(notes) if notes else None,
        "samples_without_note": sum(
            s["midi_candidate"] is None for s in samples
        ),
        "duration_min": min(durations) if durations else None,
        "duration_max": max(durations) if durations else None,
        "total_audio_mib": round(
            sum(s["size_bytes"] for s in samples) / 1048576,
            2
        ),
        "instrument_types": dict(Counter(
            i["extension"] for i in instruments
        ))
    }

    return {
        "analyzer_version": VERSION,
        "library": source.name,
        "summary": summary,
        "samples": samples,
        "instruments": instruments,
        "errors": errors
    }


def save_reports(report, destination):
    from .safety import validate_new_destination, stream_identity, cleanup_owned
    destination = Path(destination)
    if destination.is_symlink():
        raise FileExistsError(destination)
    destination.mkdir(parents=True, exist_ok=True)
    json_path = destination / "analysis.json"
    csv_path = destination / "samples.csv"
    validate_new_destination(json_path)
    if report["samples"]:
        validate_new_destination(csv_path)
    owned = []
    try:
        with json_path.open("x", encoding="utf-8") as file:
            owned.append((json_path, stream_identity(file)))
            json.dump(report, file, indent=2, ensure_ascii=False)
        if report["samples"]:
            with csv_path.open("x", encoding="utf-8", newline="") as file:
                owned.append((csv_path, stream_identity(file)))
                writer = csv.DictWriter(file, fieldnames=list(report["samples"][0]))
                writer.writeheader()
                writer.writerows(report["samples"])
    except BaseException:
        for path, identity in reversed(owned):
            cleanup_owned(path, identity)
        raise
    return json_path


def main():
    parser = argparse.ArgumentParser(
        description="SZM Library Analyzer"
    )

    parser.add_argument(
        "source",
        help="Original sample library directory"
    )

    parser.add_argument(
        "--report",
        default="reports/latest",
        help="Report output directory"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    source = Path(args.source).expanduser().resolve()
    destination = Path(args.report).expanduser().resolve()

    if destination == source or source in destination.parents:
        parser.error("Reports must be outside the source library.")

    report = analyze_library(source)
    output = save_reports(report, destination)

    print()
    print("SZM LIBRARY ANALYZER", VERSION)
    print("=" * 50)
    print("Library:", report["library"])
    print()

    for key, value in report["summary"].items():
        print(f"{key:27}: {value}")

    print()
    print("Report:", output.resolve())
    print("Source files: unchanged")

    if report["errors"]:
        print("WARNING: Some samples could not be read.")


if __name__ == "__main__":
    main()
