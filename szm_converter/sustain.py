"""
SZM Library Converter v0.3.1.
Non-destructive sustain preset generation.
"""

import argparse
import json
import xml.etree.ElementTree as ET

from pathlib import Path

from .safety import validate_new_destination

from szm_converter.safety import exclusive_output

import soundfile as sf

from .converter import safe_source


VERSION = "0.3.1"


def validate_loop(loop, frames, start=0):

    if loop.get("loop_status") != "candidate":
        raise ValueError("Loop requires review")

    begin = loop.get("loop_start")
    end = loop.get("loop_end")
    crossfade = loop.get("loop_crossfade")

    if any(
        type(value) is not int
        for value in (begin, end, crossfade)
    ):
        raise ValueError("Invalid loop values")

    if not 0 <= start <= begin < end < frames:
        raise ValueError("Invalid loop boundaries")

    if not 0 < crossfade <= (end - begin) // 2:
        raise ValueError("Invalid crossfade length")

    if begin - crossfade < start:
        raise ValueError("Crossfade precedes sample start")

    return {
        "loopEnabled": "true",
        "loopStart": str(begin),
        "loopEnd": str(end),
        "loopCrossfade": str(crossfade)
    }


def create_sustain(fast_preset, loops, destination):

    fast_preset = Path(fast_preset).resolve()
    destination = validate_new_destination(destination)
    folder = fast_preset.parent

    if destination.parent != folder:
        raise ValueError(
            "Preset must share the sample directory"
        )

    if destination.exists():
        raise FileExistsError(destination)

    tree = ET.parse(fast_preset)
    root = tree.getroot()

    if root.tag != "DecentSampler":
        raise ValueError("Invalid preset")

    index = {}

    for loop in loops:

        filename = loop["file"]

        if filename in index:
            raise ValueError("Duplicate loop entry")

        index[filename] = loop

    samples = root.findall(".//sample")

    if not samples:
        raise ValueError("Empty preset")

    applied = 0

    for sample in samples:

        filename = sample.get("path")

        if not filename:
            raise ValueError("Missing sample path")

        if filename not in index:
            raise ValueError(
                f"Missing loop: {filename}"
            )

        path = safe_source(folder, filename)
        info = sf.info(path)

        start = int(sample.get("start", "0"))

        attributes = validate_loop(
            index[filename],
            info.frames,
            start
        )

        sample.attrib.update(attributes)
        applied += 1

    groups = root.find("groups")

    if groups is not None:
        groups.set("release", "0.6")

    ET.indent(tree, space="  ")

    with exclusive_output(destination) as file:

        tree.write(
            file,
            encoding="utf-8",
            xml_declaration=True
        )

    return {
        "version": VERSION,
        "zones": len(samples),
        "loops_applied": applied,
        "preset": str(destination)
    }


def main():

    parser = argparse.ArgumentParser(
        description="SZM Sustain Preset Generator"
    )

    parser.add_argument("preset")
    parser.add_argument("--loops", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    loops = json.loads(
        Path(args.loops).read_text(
            encoding="utf-8"
        )
    )

    result = create_sustain(
        args.preset,
        loops,
        args.output
    )

    print("SZM SUSTAIN ENGINE", VERSION)
    print("=" * 65)

    for key, value in result.items():
        print(f"{key:20}: {value}")

    print("Original presets: unchanged")
    print("Audio files: unchanged")


if __name__ == "__main__":
    main()
