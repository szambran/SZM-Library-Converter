"""SZM basic SFZ importer."""

import argparse
import json
import re
import math

from pathlib import Path
from .integrity import safe_file

VERSION = "0.5.0"

SUPPORTED = {
    "sample", "key", "pitch_keycenter",
    "lokey", "hikey", "lovel", "hivel",
    "offset", "tune"
}

TOKEN = re.compile(
    r"<([a-zA-Z_]+)>|"
    r"([a-zA-Z_][a-zA-Z_0-9]*)\s*="
)

NOTES = {
    "C": 0, "D": 2, "E": 4,
    "F": 5, "G": 7, "A": 9, "B": 11
}


def midi_note(value):
    value = str(value).strip()

    if re.fullmatch(r"\d+", value):
        midi = int(value)
    else:
        match = re.fullmatch(
            r"([A-Ga-g])([#b]?)(-?\d+)", value
        )

        if not match:
            raise ValueError(f"Invalid note: {value}")

        note, accidental, octave = match.groups()

        midi = (
            (int(octave) + 1) * 12
            + NOTES[note.upper()]
            + {"": 0, "#": 1, "b": -1}[accidental]
        )

    if not 0 <= midi <= 127:
        raise ValueError("Invalid MIDI note")

    return midi


def parse_sfz(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)

    if re.search(r"^\s*#", text, re.M):
        raise ValueError("Unsupported SFZ directive")

    matches = list(TOKEN.finditer(text))

    if not matches:
        raise ValueError("Empty SFZ")

    if text[:matches[0].start()].strip():
        raise ValueError("Unexpected content")

    global_values = {}
    group_values = {}
    control_values = {}
    regions = []

    section = None
    current = None

    for i, match in enumerate(matches):
        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        value = text[match.end():end].strip()
        header, opcode = match.groups()

        if header:
            if value:
                raise ValueError("Unexpected header content")

            section = header.lower()

            if section == "global":
                global_values = {}
                group_values = {}
                current = global_values

            elif section == "group":
                group_values = {}
                current = group_values

            elif section == "control":
                current = control_values

            elif section == "region":
                current = {
                    **global_values,
                    **group_values
                }

                regions.append({
                    "values": current,
                    "default_path": control_values.get(
                        "default_path", ""
                    )
                })

            else:
                raise ValueError(
                    f"Unsupported section: {section}"
                )

        else:
            if current is None or not value:
                raise ValueError("Invalid opcode")

            allowed = (
                {"default_path"}
                if section == "control"
                else SUPPORTED
            )

            if opcode not in allowed:
                raise ValueError(
                    f"Unsupported opcode: {opcode}"
                )

            if opcode == "key":
                current.update({
                    "pitch_keycenter": value,
                    "lokey": value,
                    "hikey": value
                })
            else:
                current[opcode] = value

    if not regions:
        raise ValueError("No SFZ regions")

    return regions


def import_sfz(path):
    path = Path(path).resolve()
    source = path.parent

    regions = parse_sfz(
        path.read_text(encoding="utf-8-sig")
    )

    zones = []

    for region in regions:
        values = region["values"]

        if "sample" not in values:
            raise ValueError("Missing sample")

        prefix = region["default_path"].replace("\\", "/")
        filename = values["sample"].replace("\\", "/")

        if prefix and not prefix.endswith("/"):
            prefix += "/"

        for item in (prefix, filename):
            if (
                Path(item).is_absolute()
                or re.match(r"^[A-Za-z]:", item)
                or ".." in Path(item).parts
            ):
                raise ValueError("Unsafe sample path")

        audio = safe_file(source, prefix + filename)

        root = midi_note(
            values.get("pitch_keycenter", "60")
        )

        low = midi_note(values.get("lokey", "0"))
        high = midi_note(values.get("hikey", "127"))

        lovel = int(values.get("lovel", "1"))
        hivel = int(values.get("hivel", "127"))

        start = int(values.get("offset", "0"))
        tune = float(values.get("tune", "0"))

        if not 0 <= low <= high <= 127:
            raise ValueError("Invalid note range")

        if not 0 <= lovel <= hivel <= 127 or hivel == 0:
            raise ValueError("Invalid velocity range")

        if start < 0:
            raise ValueError("Invalid offset")

        if not math.isfinite(tune) or not -100 <= tune <= 100:
            raise ValueError("Invalid tuning")

        zones.append({
            "file": audio.relative_to(source).as_posix(),
            "root_note": root,
            "lo_note": low,
            "hi_note": high,
            "lo_vel": max(1, lovel),
            "hi_vel": hivel,
            "start": start,
            "tune_cents": tune
        })

    return {
        "sfz_version": VERSION,
        "instrument": path.stem,
        "zones": zones,
        "summary": {
            "regions": len(zones),
            "unique_samples": len({
                zone["file"] for zone in zones
            })
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="SZM basic SFZ importer"
    )

    parser.add_argument("source")
    parser.add_argument("--output", required=True)

    args = parser.parse_args()
    result = import_sfz(args.source)

    with Path(args.output).open(
        "x", encoding="utf-8"
    ) as file:
        json.dump(
            result, file,
            indent=2,
            allow_nan=False
        )

    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
