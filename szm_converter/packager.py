"""SZM Decent Sampler library packager."""

import argparse
import json
import zipfile
import xml.etree.ElementTree as ET

from pathlib import Path

from .safety import validate_new_destination

from szm_converter.safety import stream_identity, cleanup_owned

from .integrity import (
    safe_file,
    build_manifest,
    verify_manifest
)


VERSION = "0.4.0"


def package_library(source, destination):

    source = Path(source).resolve()
    destination = validate_new_destination(destination)

    if not source.is_dir():
        raise ValueError("Invalid source directory")

    if destination.suffix.lower() != ".dslibrary":
        raise ValueError("Invalid output extension")

    if destination.exists():
        raise FileExistsError(destination)

    if destination.is_relative_to(source):
        raise ValueError("Output must be outside source")

    presets = sorted(source.glob("*.dspreset"))

    if not presets:
        raise ValueError("No presets found")

    files = set()
    audio_files = set()
    total_zones = 0

    for preset in presets:

        safe_file(source, preset.name)

        tree = ET.parse(preset)
        root = tree.getroot()

        if root.tag != "DecentSampler":
            raise ValueError("Invalid preset")

        samples = list(root.iter("sample"))

        if not samples:
            raise ValueError("Preset contains no samples")

        files.add(preset.name)

        for sample in samples:

            filename = sample.get("path")

            if not filename:
                raise ValueError("Missing sample path")

            path = safe_file(source, filename)

            if path.suffix.lower() != ".wav":
                raise ValueError("Unsupported sample format")

            if Path(filename).as_posix() != filename:
                raise ValueError("Noncanonical sample path")

            if "\\" in filename:
                raise ValueError("Invalid sample path")

            files.add(filename)
            audio_files.add(filename)

            total_zones += 1

        # Optional graphical resources.
        for element in root.iter():

            for attribute in (
                "bgImage",
                "customSkinImage",
                "image"
            ):

                filename = element.get(attribute)

                if filename:

                    safe_file(source, filename)

                    if (
                        Path(filename).as_posix() != filename
                        or "\\" in filename
                    ):
                        raise ValueError("Invalid resource path")

                    files.add(filename)

    manifest = build_manifest(source, files)

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    identity = None

    try:

        with destination.open("xb") as stream:

            identity = stream_identity(stream)

            with zipfile.ZipFile(
                stream,
                mode="w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=6,
                allowZip64=True
            ) as archive:

                for filename in sorted(files):

                    archive.write(
                        safe_file(source, filename),
                        arcname=filename
                    )

        with zipfile.ZipFile(destination) as archive:

            if archive.testzip() is not None:
                raise ValueError("Archive verification failed")

            if set(archive.namelist()) != files:
                raise ValueError("Archive content mismatch")

            import hashlib

            for filename in files:

                digest = hashlib.sha256()

                with archive.open(filename) as stream:

                    for block in iter(
                        lambda: stream.read(1024 * 1024),
                        b""
                    ):
                        digest.update(block)

                if (
                    digest.hexdigest()
                    != manifest["files"][filename]["sha256"]
                ):
                    raise ValueError("Archive hash mismatch")

        if not verify_manifest(source, manifest)["valid"]:
            raise ValueError("Source changed during packaging")

    except BaseException:

        cleanup_owned(destination, identity)

        raise

    return {
        "packager_version": VERSION,
        "presets": len(presets),
        "zones": total_zones,
        "unique_audio_files": len(audio_files),
        "archive_entries": len(files),
        "size_bytes": destination.stat().st_size,
        "integrity_verified": True,
        "library": str(destination)
    }


def main():

    parser = argparse.ArgumentParser(
        description="SZM Library Packager"
    )

    parser.add_argument("source")
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    result = package_library(
        args.source,
        args.output
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
