"""
SZM Library Converter v0.2.0.

Non-destructive Decent Sampler export.
"""

import argparse
import json
import re
import shutil
import xml.etree.ElementTree as ET

from pathlib import Path

from .safety import validate_new_destination

from szm_converter.safety import output_identity, cleanup_owned

import numpy as np
import soundfile as sf


VERSION = "0.2.0"


def load_json(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def safe_source(source, filename):
    relative = Path(filename)

    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe sample path: {filename}")

    path = (source / relative).resolve()

    if not path.is_relative_to(source):
        raise ValueError(f"External sample: {filename}")

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


def validate_mapping(mapping):

    if mapping.get("status") != "ready_for_preview":
        raise ValueError("Mapping requires review")

    if not mapping.get("complete_scan"):
        raise ValueError("Incomplete source scan")

    if mapping.get("review"):
        raise ValueError("Unresolved mapping conflicts")

    zones = mapping.get("zones", [])

    if not zones:
        raise ValueError("Empty instrument")

    occupied = set()

    for zone in zones:

        for key in (
            "root_note", "lo_note", "hi_note",
            "lo_vel", "hi_vel"
        ):
            if type(zone.get(key)) is not int:
                raise ValueError(f"Invalid {key}")

        if not (
            0 <= zone["lo_note"]
            <= zone["root_note"]
            <= zone["hi_note"] <= 127
        ):
            raise ValueError("Invalid note range")

        if not (
            1 <= zone["lo_vel"]
            <= zone["hi_vel"] <= 127
        ):
            raise ValueError("Invalid velocity range")

        for note in range(
            zone["lo_note"], zone["hi_note"] + 1
        ):
            for velocity in range(
                zone["lo_vel"], zone["hi_vel"] + 1
            ):
                key = (note, velocity)

                if key in occupied:
                    raise ValueError(
                        f"Overlapping zone: {key}"
                    )

                occupied.add(key)

    return zones


def convert_audio(source, destination):

    with sf.SoundFile(str(source), mode="r") as audio:

        sr = audio.samplerate
        channels = audio.channels
        frames = audio.frames

        if channels not in (1, 2):
            raise ValueError("Unsupported channel count")

        if frames <= 0:
            raise ValueError("Empty sample")

        written = 0

        with sf.SoundFile(
            str(destination),
            mode="w",
            samplerate=sr,
            channels=channels,
            format="WAV",
            subtype="PCM_24"
        ) as output:

            for block in audio.blocks(
                blocksize=65536,
                dtype="float64",
                always_2d=True
            ):

                if not np.all(np.isfinite(block)):
                    raise ValueError("Invalid audio values")

                if np.max(np.abs(block)) > 1.0:
                    raise ValueError(
                        "Audio exceeds PCM full scale"
                    )

                output.write(block)
                written += len(block)

        if written != frames:
            raise ValueError("Frame count mismatch")

    return {
        "sample_rate": sr,
        "channels": channels,
        "frames": frames,
        "subtype": "PCM_24"
    }


def create_preset(zones, destination, fast=False):

    root = ET.Element("DecentSampler")

    groups = ET.SubElement(root, "groups", {
        "attack": "0.005",
        "decay": "0.1",
        "sustain": "1.0",
        "release": "0.4"
    })

    group = ET.SubElement(groups, "group")

    for zone in zones:

        attributes = {
            "path": zone["output_file"],
            "rootNote": str(zone["root_note"]),
            "loNote": str(zone["lo_note"]),
            "hiNote": str(zone["hi_note"]),
            "loVel": str(zone["lo_vel"]),
            "hiVel": str(zone["hi_vel"])
        }

        if fast:
            attributes["start"] = str(
                zone["suggested_start"]
            )

        ET.SubElement(group, "sample", attributes)

    tree = ET.ElementTree(root)

    ET.indent(tree, space="  ")

    with Path(destination).open("xb") as file:
        tree.write(
            file,
            encoding="utf-8",
            xml_declaration=True
        )


def convert_library(
    source,
    mapping,
    onsets,
    destination,
    name="Converted Instrument"
):

    source = Path(source).expanduser().resolve()
    destination = validate_new_destination(destination)

    if not source.is_dir():
        raise ValueError("Source directory not found")

    if (
        destination == source
        or destination.is_relative_to(source)
        or source.is_relative_to(destination)
    ):
        raise ValueError(
            "Source and output must be separate"
        )

    if destination.exists():
        raise FileExistsError(destination)

    if not re.fullmatch(
        r"[A-Za-z0-9 _-]{1,80}", name
    ):
        raise ValueError("Invalid instrument name")

    zones = validate_mapping(mapping)

    onset_index = {}

    for item in onsets:
        filename = item["file"]

        if filename in onset_index:
            raise ValueError("Duplicate onset entry")

        onset_index[filename] = item

    # Validate source paths before creating output.
    for zone in zones:
        safe_source(source, zone["file"])

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    destination.mkdir()
    identity = output_identity(destination)

    converted = []
    copied = {}

    try:
        sample_dir = destination / "Samples"
        sample_dir.mkdir()

        for index, zone in enumerate(zones, 1):

            filename = zone["file"]
            original = safe_source(source, filename)

            if filename not in copied:

                layer = re.sub(
                    r"[^A-Za-z0-9_-]",
                    "_",
                    str(zone.get("layer", "default"))
                )

                target_name = (
                    f"Sample_{index:03d}_"
                    f"{zone['root_note']:03d}_"
                    f"{layer}.wav"
                )

                relative = f"Samples/{target_name}"

                info = convert_audio(
                    original,
                    destination / relative
                )

                copied[filename] = (relative, info)

            relative, info = copied[filename]

            onset = onset_index.get(filename, {})

            start = 0

            if onset.get("onset_status") == "detected":

                if (
                    onset.get("sample_rate")
                    != info["sample_rate"]
                    or onset.get("frames")
                    != info["frames"]
                ):
                    raise ValueError(
                        f"Stale onset report: {filename}"
                    )

                start = onset.get("suggested_start", 0)

                if (
                    type(start) is not int
                    or not 0 <= start < info["frames"]
                ):
                    raise ValueError(
                        f"Invalid start: {filename}"
                    )

            converted.append({
                **zone,
                **info,
                "output_file": relative,
                "suggested_start": start
            })

            print(
                f"{index:3}/{len(zones):3} | "
                f"MIDI {zone['root_note']:3} | "
                f"{zone.get('layer', 'default'):8} | "
                f"Start: {start}"
            )

        presets = [
            f"{name} Natural.dspreset",
            f"{name} Fast.dspreset"
        ]

        create_preset(
            converted,
            destination / presets[0]
        )

        create_preset(
            converted,
            destination / presets[1],
            fast=True
        )

        report = {
            "converter_version": VERSION,
            "instrument": name,
            "selection_policy": mapping.get(
                "selection_policy"
            ),
            "zones": len(converted),
            "unique_audio_files": len(copied),
            "presets": presets,
            "audio_format": "WAV PCM_24",
            "loops_enabled": False,
            "samples": converted
        }

        with (
            destination / "conversion-report.json"
        ).open("x", encoding="utf-8") as file:

            json.dump(
                report, file,
                indent=2, ensure_ascii=False
            )

    except BaseException:
        # Only remove the new output directory.
        cleanup_owned(destination, identity)
        raise

    return report


def main():

    parser = argparse.ArgumentParser(
        description="SZM Decent Sampler Converter"
    )

    parser.add_argument("source")
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--onsets", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--name",
        default="Converted Instrument"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    print("SZM LIBRARY CONVERTER", VERSION)
    print("=" * 65)

    report = convert_library(
        args.source,
        load_json(args.mapping),
        load_json(args.onsets),
        args.output,
        args.name
    )

    print()
    print("CONVERSION COMPLETE")
    print("=" * 65)
    print("Zones:", report["zones"])
    print("Audio files:", report["unique_audio_files"])
    print("Presets:", report["presets"])
    print("Output:", Path(args.output).resolve())
    print("Source files: unchanged")


if __name__ == "__main__":
    main()
