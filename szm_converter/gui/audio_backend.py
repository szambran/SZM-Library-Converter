"""GUI integration for onset and sustain analysis."""

from pathlib import Path
from collections import Counter

import soundfile as sf

from szm_converter.converter import (
    validate_mapping,
    safe_source
)
from szm_converter.onset import analyze_onset
from szm_converter.loops import analyze_loop
from szm_converter.sustain import validate_loop
from szm_converter.integrity import (
    build_manifest,
    verify_manifest
)


def analyze_audio(source, mapping, progress=None):

    source = Path(source).resolve()

    if not source.is_dir():
        raise ValueError("Source directory not found")

    zones = validate_mapping(mapping)

    filenames = sorted({
        zone["file"] for zone in zones
    })

    manifest = build_manifest(source, filenames)

    samples = []

    for index, filename in enumerate(filenames, 1):

        path = safe_source(source, filename)
        info = sf.info(path)

        onset = analyze_onset(path)

        start = 0

        if onset.get("onset_status") == "detected":
            start = onset["suggested_start"]

        loop = analyze_loop(
            path,
            start_frame=start,
            min_loop_seconds=0.9,
            crossfade_ms=150,
            min_correlation=0.65
        )

        if loop["loop_status"] == "candidate":
            try:
                validate_loop(
                    loop,
                    info.frames,
                    start
                )
            except ValueError as exc:
                loop["loop_status"] = "review_required"
                loop["error"] = str(exc)

        sample = {
            "file": filename,
            "sample_rate": info.samplerate,
            "frames": info.frames,
            "suggested_start": start,
            "onset": onset,
            **loop
        }

        samples.append(sample)

        if progress is not None:
            progress(index, len(filenames), sample)

    integrity = verify_manifest(source, manifest)

    if not integrity["valid"]:
        raise ValueError(
            "Source files changed during audio analysis"
        )

    counts = Counter(
        sample["loop_status"] for sample in samples
    )

    candidates = counts.get("candidate", 0)

    correlations = [
        sample["correlation"]
        for sample in samples
        if sample["loop_status"] == "candidate"
    ]

    return {
        "audio_version": "0.7.1",
        "source": str(source),
        "mapping": mapping,
        "manifest": manifest,
        "integrity": integrity,
        "samples": samples,
        "summary": {
            "analyzed_samples": len(samples),
            "mapped_zones": len(zones),
            "loop_candidates": candidates,
            "review_items": len(samples) - candidates,
            "minimum_correlation": (
                min(correlations)
                if correlations else None
            ),
            "maximum_correlation": (
                max(correlations)
                if correlations else None
            ),
            "status_counts": dict(counts),
            "ready_for_sustain": (
                candidates == len(samples)
            )
        }
    }
