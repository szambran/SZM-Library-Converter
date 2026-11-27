"""GUI integration for library export."""

from pathlib import Path

from szm_converter.safety import output_identity, cleanup_owned

from szm_converter.sfz_export import export_sfz
from szm_converter.packager import package_library


def export_library(source, parent, create_package=True):

    source = Path(source).resolve()
    parent = Path(parent).resolve()

    if not source.is_file():
        raise ValueError("Source SFZ not found")

    if not parent.is_dir():
        raise ValueError("Destination folder not found")

    name = source.stem

    destination = parent / f"{name} Converted"
    package = parent / f"{name}.dslibrary"

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))

    if create_package and (
        package.exists() or package.is_symlink()
    ):
        raise FileExistsError(str(package))

    conversion = export_sfz(source, destination)

    packaging = None
    identity = output_identity(destination)

    try:
        if create_package:
            packaging = package_library(
                destination, package
            )
    except BaseException:
        cleanup_owned(destination, identity)
        raise

    return {
        "instrument": name,
        "destination": str(destination),
        "package": str(package) if create_package else None,
        "conversion": conversion,
        "packaging": packaging
    }


def export_acoustic(source, mapping, parent,
                    create_package=True, audio_result=None,
                    tuning_result=None, approved_files=None):

    import re
    import json
    import shutil
    import soundfile as sf
    import xml.etree.ElementTree as ET

    from szm_converter.converter import (
        convert_library,
        validate_mapping,
        safe_source
    )
    from szm_converter.onset import analyze_onset
    from szm_converter.tuning_export import export_tuned
    from szm_converter.gui.tuning_approval import (
        prepare_approved_decisions
    )
    from szm_converter.sustain import (
        create_sustain,
        validate_loop
    )
    from szm_converter.integrity import (
        build_manifest,
        verify_manifest
    )

    source = Path(source).resolve()
    parent = Path(parent).resolve()

    if not source.is_dir():
        raise ValueError("Source directory not found")

    if not parent.is_dir():
        raise ValueError("Destination folder not found")

    if parent == source or parent.is_relative_to(source):
        raise ValueError("Destination must be outside source")

    name = re.sub(
        r"[^A-Za-z0-9 _-]", "_", source.name
    ).strip()[:80] or "Converted Instrument"

    destination = parent / f"{name} Converted"
    package = parent / f"{name}.dslibrary"

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))

    if create_package and (
        package.exists() or package.is_symlink()
    ):
        raise FileExistsError(str(package))

    zones = validate_mapping(mapping)

    filenames = sorted({
        zone["file"] for zone in zones
    })

    onsets = []
    audio_index = {}

    if audio_result is not None:

        if Path(audio_result["source"]).resolve() != source:
            raise ValueError("Audio source mismatch")

        if audio_result["mapping"] != mapping:
            raise ValueError("Audio mapping mismatch")

        if not audio_result["summary"]["ready_for_sustain"]:
            raise ValueError("Sustain analysis requires review")

        manifest = audio_result["manifest"]

        if set(manifest["files"]) != set(filenames):
            raise ValueError("Audio manifest mismatch")

        for sample in audio_result["samples"]:

            filename = sample["file"]

            if filename in audio_index:
                raise ValueError("Duplicate audio analysis")

            audio_index[filename] = sample

        if set(audio_index) != set(filenames):
            raise ValueError("Incomplete audio analysis")

    else:

        manifest = build_manifest(source, filenames)

    approval = None

    if tuning_result is not None:

        if Path(tuning_result["source"]).resolve() != source:
            raise ValueError("Tuning source mismatch")

        if tuning_result["mapping"] != mapping:
            raise ValueError("Tuning mapping mismatch")

        tuning_manifest = tuning_result["manifest"]

        if set(tuning_manifest["files"]) != set(filenames):
            raise ValueError("Tuning manifest mismatch")

        if tuning_manifest != manifest:
            raise ValueError(
                "Source fingerprints differ from tuning analysis"
            )

        approval = prepare_approved_decisions(
            tuning_result,
            approved_files if approved_files is not None else []
        )

        references = {}

        for zone in zones:

            filename = zone["file"]
            midi = zone["root_note"]

            if filename in references:
                if references[filename] != midi:
                    raise ValueError(
                        "Conflicting reference notes"
                    )

            references[filename] = midi

        for decision in approval["decisions"]:

            if decision["reference_midi"] != references[
                decision["file"]
            ]:
                raise ValueError("Tuning root note mismatch")

    elif approved_files:
        raise ValueError("Missing tuning analysis")

    def check_integrity():

        result = verify_manifest(source, manifest)

        if not result["valid"]:
            raise ValueError(
                "Source files changed since analysis"
            )

        return result

    check_integrity()

    for filename in filenames:

        original = safe_source(source, filename)

        if audio_result is not None:

            sample = audio_index[filename]
            info = sf.info(original)

            if (
                info.frames != sample["frames"]
                or info.samplerate != sample["sample_rate"]
            ):
                raise ValueError("Audio metadata mismatch")

            validate_loop(
                sample,
                info.frames,
                sample["suggested_start"]
            )

            result = sample["onset"]

        else:

            result = analyze_onset(original)

        onsets.append({
            **result,
            "file": filename
        })

    check_integrity()

    conversion = None
    sustain = None
    tuned = None
    packaging = None
    destination_identity = None
    package_identity = None

    try:

        conversion = convert_library(
            source,
            mapping,
            onsets,
            destination,
            name=name
        )
        destination_identity = output_identity(destination)

        if audio_result is not None:

            converted_loops = {}

            for sample in conversion["samples"]:

                original = audio_index[sample["file"]]
                output_file = sample["output_file"]

                if (
                    sample["suggested_start"]
                    != original["suggested_start"]
                ):
                    raise ValueError("Sample start mismatch")

                info = sf.info(
                    safe_source(destination, output_file)
                )

                if (
                    info.frames != original["frames"]
                    or info.samplerate != original["sample_rate"]
                ):
                    raise ValueError("Converted audio mismatch")

                loop = {
                    **original,
                    "file": output_file
                }

                validate_loop(
                    loop,
                    info.frames,
                    sample["suggested_start"]
                )

                if output_file in converted_loops:
                    if converted_loops[output_file] != loop:
                        raise ValueError("Conflicting loop data")

                converted_loops[output_file] = loop

            fast = destination / f"{name} Fast.dspreset"
            target = destination / f"{name} Sustain.dspreset"

            tree = ET.parse(fast)

            for zone in tree.findall(".//sample"):

                loop = converted_loops[zone.get("path")]

                if int(zone.get("start", "0")) != loop["suggested_start"]:
                    raise ValueError("Fast preset start mismatch")

            sustain = create_sustain(
                fast,
                list(converted_loops.values()),
                target
            )

            if sustain["loops_applied"] != len(zones):
                raise ValueError("Incomplete Sustain preset")

        if approval is not None:

            original_decisions = {
                decision["file"]: decision
                for decision in approval["decisions"]
            }

            converted_decisions = {}

            for sample in conversion["samples"]:

                original = original_decisions[
                    sample["file"]
                ]

                output_file = sample["output_file"]

                decision = {
                    **original,
                    "file": output_file
                }

                if output_file in converted_decisions:

                    if converted_decisions[output_file] != decision:
                        raise ValueError(
                            "Conflicting converted tuning decisions"
                        )

                converted_decisions[output_file] = decision

            converted_manifest = build_manifest(
                destination,
                sorted(converted_decisions)
            )

            natural = (
                destination / f"{name} Natural.dspreset"
            )

            target = (
                destination / f"{name} Tuned.dspreset"
            )

            expected_corrections = sum(
                original_decisions[zone["file"]]["action"]
                == "propose"
                for zone in zones
            )

            check_integrity()

            tuned = export_tuned(
                natural,
                target,
                converted_manifest,
                list(converted_decisions.values()),
                approved=True
            )

            if tuned["zones"] != len(zones):
                raise ValueError("Incomplete Tuned preset")

            if tuned["corrections"] != expected_corrections:
                raise ValueError(
                    "Incorrect number of tuning corrections"
                )

            if not verify_manifest(
                destination, converted_manifest
            )["valid"]:
                raise ValueError(
                    "Converted samples changed during tuning export"
                )

            tuned["approved_files"] = approval["approved_files"]
            tuned["approved_samples"] = len(
                approval["approved_files"]
            )
            tuned["applied_zones"] = tuned["corrections"]
            tuned["approved_corrections"] = approval["corrections"]
            tuned["source_audio_modified"] = False

        integrity = check_integrity()

        report = {
            "export_version": "0.7.5",
            "source": str(source),
            "source_integrity": integrity,
            "sustain": sustain,
            "tuned": tuned
        }

        with (destination / "audio-export-report.json").open(
            "x", encoding="utf-8"
        ) as file:

            json.dump(report, file, indent=2, ensure_ascii=False)

        if create_package:

            packaging = package_library(
                destination, package
            )
            package_identity = output_identity(package)

        check_integrity()

    except BaseException:

        if packaging is not None:
            cleanup_owned(package, package_identity)

        if conversion is not None:
            cleanup_owned(destination, destination_identity)

        raise

    return {
        "instrument": name,
        "destination": str(destination),
        "package": str(package) if create_package else None,
        "conversion": conversion,
        "sustain": sustain,
        "tuned": tuned,
        "source_integrity": integrity,
        "packaging": packaging
    }
