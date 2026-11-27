"""Non-destructive SFZ to Decent Sampler export."""

import argparse
import json
import shutil
import xml.etree.ElementTree as ET

from pathlib import Path

from .safety import validate_new_destination

from szm_converter.safety import output_identity, cleanup_owned

import soundfile as sf

from .sfz import import_sfz
from .converter import convert_audio
from .integrity import (
    safe_file,
    build_manifest,
    verify_manifest
)

VERSION = "0.5.0"


def export_sfz(source, destination):

    source = Path(source).resolve()
    destination = validate_new_destination(destination)
    root = source.parent

    if destination.exists():
        raise FileExistsError(destination)

    if (
        destination.is_relative_to(root)
        or root.is_relative_to(destination)
    ):
        raise ValueError("Source and output must be separate")

    report = import_sfz(source)
    zones = report["zones"]

    filenames = sorted({
        zone["file"] for zone in zones
    })

    manifest = build_manifest(
        root, [source.name] + filenames
    )

    # Validate all samples before creating output.
    metadata = {}

    for filename in filenames:

        path = safe_file(root, filename)
        info = sf.info(str(path))

        if info.frames <= 0:
            raise ValueError("Empty audio sample")

        if info.channels not in (1, 2):
            raise ValueError("Unsupported channel count")

        metadata[filename] = info

    for zone in zones:

        info = metadata[zone["file"]]

        if not 0 <= zone["start"] < info.frames:
            raise ValueError(
                f"Offset outside sample: {zone['file']}"
            )

    destination.mkdir(parents=True, exist_ok=False)
    identity = output_identity(destination)

    try:

        samples_dir = destination / "Samples"
        samples_dir.mkdir()

        copied = {}

        for index, filename in enumerate(filenames, 1):

            relative = f"Samples/Sample_{index:04d}.wav"

            convert_audio(
                safe_file(root, filename),
                destination / relative
            )

            copied[filename] = relative

        instrument = ET.Element("DecentSampler")

        groups = ET.SubElement(instrument, "groups", {
            "attack": "0",
            "decay": "0",
            "sustain": "1",
            "release": "0"
        })

        group = ET.SubElement(groups, "group")

        for zone in zones:

            attributes = {
                "path": copied[zone["file"]],
                "rootNote": str(zone["root_note"]),
                "loNote": str(zone["lo_note"]),
                "hiNote": str(zone["hi_note"]),
                "loVel": str(zone["lo_vel"]),
                "hiVel": str(zone["hi_vel"]),
                "start": str(zone["start"]),
                "tuning": f"{zone['tune_cents'] / 100:.6f}"
            }

            ET.SubElement(group, "sample", attributes)

        preset = destination / "Imported.dspreset"

        tree = ET.ElementTree(instrument)
        ET.indent(tree, space="  ")

        with preset.open("xb") as file:

            tree.write(
                file,
                encoding="utf-8",
                xml_declaration=True
            )

        if not verify_manifest(root, manifest)["valid"]:
            raise ValueError("Source integrity check failed")

        result = {
            "version": VERSION,
            "instrument": report["instrument"],
            "regions": len(zones),
            "unique_samples": len(copied),
            "preset": preset.name,
            "integrity_verified": True,
            "audio_format": "WAV PCM_24",
            "source_modified": False,
            "sample_mapping": copied
        }

        with (
            destination / "sfz-conversion-report.json"
        ).open("x", encoding="utf-8") as file:

            json.dump(result, file, indent=2)

    except BaseException:

        cleanup_owned(destination, identity)
        raise

    return result


def main():

    parser = argparse.ArgumentParser(
        description="SZM SFZ to Decent Sampler"
    )

    parser.add_argument("source")
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    result = export_sfz(args.source, args.output)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
