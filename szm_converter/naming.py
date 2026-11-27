"""
SZM Library Converter
Musical filename recognition.

Supports Latin and Anglo-Saxon note names.
Filename information is treated as candidate metadata.
"""

import re
from pathlib import Path


NOTE_VALUES = {
    "c": 0, "do": 0,
    "d": 2, "re": 2,
    "e": 4, "mi": 4,
    "f": 5, "fa": 5,
    "g": 7, "sol": 7,
    "a": 9, "la": 9,
    "b": 11, "si": 11, "ti": 11
}

CHROMATIC_NAMES = [
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B"
]

NOTE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(sol|do|re|mi|fa|la|si|ti|[A-G])"
    r"([#b]?)"
    r"(-?\d{1,2})?"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE
)


def parse_filename(filename):
    stem = Path(filename).stem
    stem = stem.replace("♯", "#").replace("♭", "b")

    result = {
        "note_candidate": None,
        "pitch_class": None,
        "octave_candidate": None,
        "midi_candidate": None,
        "sequence_index": None,
        "variant_index": None,
        "notation": None
    }

    # Leading sequence number
    sequence = re.match(r"^(\d+)(?=[A-Za-z_-])", stem)

    if sequence:
        result["sequence_index"] = int(sequence.group(1))

    # Variant suffix: -[1], -[2], etc.
    variant = re.search(r"-\[(\d+)\]$", stem)

    if variant:
        result["variant_index"] = int(variant.group(1))
        stem = stem[:variant.start()]

    matches = list(NOTE_PATTERN.finditer(stem))

    if len(matches) != 1:
        return result

    letter, accidental, octave = matches[0].groups()
    letter = letter.lower()

    pitch_class = NOTE_VALUES[letter]

    if accidental == "#":
        pitch_class += 1
    elif accidental.lower() == "b":
        pitch_class -= 1

    result["pitch_class"] = pitch_class % 12
    result["note_candidate"] = CHROMATIC_NAMES[pitch_class % 12]
    result["notation"] = (
        "latin" if len(letter) > 1 else "anglo"
    )

    if octave is not None:
        octave = int(octave)
        result["octave_candidate"] = octave

        # Scientific pitch notation assumption.
        # Must be validated before conversion.
        midi = 12 * (octave + 1) + pitch_class

        if 0 <= midi <= 127:
            result["midi_candidate"] = midi

    return result
