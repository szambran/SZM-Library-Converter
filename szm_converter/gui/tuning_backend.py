"""Non-destructive tuning analysis for the GUI."""

from pathlib import Path
from collections import Counter
from copy import deepcopy

from szm_converter.converter import (
    validate_mapping,
    safe_source
)

from szm_converter.pitch import analyze_pitch
from szm_converter.fine_pitch import analyze_fine_pitch
from szm_converter.temporal_pitch import analyze_temporal_pitch
from szm_converter.consensus import assess_consensus

from szm_converter.integrity import (
    build_manifest,
    verify_manifest
)


VERSION = "0.7.4"


def analyze_tuning(source, mapping, progress=None):

    source = Path(source).resolve()

    if not source.is_dir():
        raise ValueError("Source directory not found")

    mapping = deepcopy(mapping)
    zones = validate_mapping(mapping)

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

    filenames = sorted(references)

    manifest = build_manifest(source, filenames)

    samples = []

    for index, filename in enumerate(filenames, 1):

        path = safe_source(source, filename)
        midi = references[filename]

        pyin = {
            **analyze_pitch(path),
            "file": filename
        }

        fine = {
            **analyze_fine_pitch(path, midi),
            "file": filename
        }

        temporal = {
            **analyze_temporal_pitch(path, midi),
            "file": filename
        }

        if pyin.get("acoustic_midi") != midi:

            pyin["pitch_class_agreement"] = False

        decision = assess_consensus(
            pyin,
            fine,
            temporal
        )

        sample = {
            **decision,
            "mapped_midi": midi,
            "temporal_status": temporal.get(
                "temporal_status"
            ),
            "pyin": pyin,
            "fine": fine,
            "temporal": temporal
        }

        samples.append(sample)

        if progress is not None:

            progress(
                index,
                len(filenames),
                sample
            )

    integrity = verify_manifest(source, manifest)

    if not integrity["valid"]:
        raise ValueError(
            "Source files changed during tuning analysis"
        )

    counts = Counter(
        sample["action"] for sample in samples
    )

    return {
        "tuning_version": VERSION,
        "mode": "advisory",
        "source": str(source),
        "mapping": mapping,
        "manifest": manifest,
        "integrity": integrity,
        "samples": samples,
        "summary": {
            "analyzed_samples": len(samples),
            "mapped_zones": len(zones),
            "actions": dict(counts),
            "preserve": (
                counts.get("preserve", 0)
                + counts.get("preserve_expression", 0)
            ),
            "propose": counts.get("propose", 0),
            "review": (
                counts.get("review", 0)
                + counts.get("mandatory_review", 0)
            ),
            "corrections_applied": 0
        }
    }
