"""
SZM Library Converter v0.3.5.
Non-destructive tuning consensus engine.
"""

import argparse
import json
import math

from collections import Counter
from pathlib import Path


VERSION = "0.3.5"


def finite(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def assess_consensus(pyin, fine, temporal):

    result = {
        "file": pyin.get("file"),
        "reference_midi": pyin.get("acoustic_midi"),
        "action": "review",
        "pyin_cents": None,
        "fine_cents": None,
        "temporal_cents": None,
        "consensus_cents": None,
        "detector_spread_cents": None,
        "suggested_correction_cents": 0.0,
        "applied_correction_cents": 0.0,
        "reason": None
    }

    def finish(action, reason):

        result["action"] = action
        result["reason"] = reason

        return result

    filename = pyin.get("file")

    if (
        not isinstance(filename, str)
        or not filename
        or fine.get("file") != filename
        or temporal.get("file") != filename
    ):
        return finish(
            "mandatory_review",
            "Sample identity mismatch"
        )

    midi = pyin.get("acoustic_midi")

    if (
        type(midi) is not int
        or not 0 <= midi <= 127
        or fine.get("reference_midi") != midi
        or temporal.get("reference_midi") != midi
    ):
        return finish(
            "mandatory_review",
            "Reference note mismatch"
        )

    if pyin.get("pitch_class_agreement") is False:

        return finish(
            "mandatory_review",
            "Filename and acoustic pitch disagree"
        )

    if pyin.get("pitch_status") != "stable_candidate":

        return finish(
            "review",
            "Unreliable initial pitch detection"
        )

    p = pyin.get("tuning_cents")
    f = fine.get("fine_tuning_cents")
    t = temporal.get("median_cents")

    probability = pyin.get("voiced_probability")
    voiced_ratio = pyin.get("voiced_ratio")
    valid_ratio = temporal.get("valid_ratio")

    values = [
        p, f, t,
        probability,
        voiced_ratio,
        valid_ratio
    ]

    if not all(finite(value) for value in values):

        return finish(
            "review",
            "Missing or invalid measurements"
        )

    result.update({
        "pyin_cents": p,
        "fine_cents": f,
        "temporal_cents": t
    })

    if not all(
        0 <= value <= 1
        for value in [
            probability,
            voiced_ratio,
            valid_ratio
        ]
    ):
        return finish(
            "review",
            "Invalid confidence values"
        )

    if max(abs(p), abs(f), abs(t)) > 45:

        return finish(
            "mandatory_review",
            "Possible root note ambiguity"
        )

    if fine.get("fine_pitch_status") != "candidate":

        return finish(
            "review",
            "Spectral measurement requires review"
        )

    temporal_status = temporal.get(
        "temporal_status"
    )

    allowed = {
        "stable",
        "stable_offset",
        "variable_pitch",
        "vibrato_candidate"
    }

    if temporal_status not in allowed:

        return finish(
            "review",
            "Temporal measurement requires review"
        )

    if valid_ratio < 1.0 or voiced_ratio < 0.80:

        return finish(
            "review",
            "Insufficient tonal coverage"
        )

    spread = max(p, f, t) - min(p, f, t)

    result["detector_spread_cents"] = round(
        spread, 3
    )

    if abs(f - t) > 5 or spread > 10:

        return finish(
            "review",
            "Pitch detectors disagree"
        )

    # pYIN is used as a consistency check.
    # The finer estimates define the center.
    center = (f + t) / 2

    result["consensus_cents"] = round(
        center, 3
    )

    expressive = temporal_status in {
        "variable_pitch",
        "vibrato_candidate"
    }

    if max(abs(p), abs(f), abs(t)) <= 10:

        if expressive:

            return finish(
                "preserve_expression",
                "Natural pitch variation"
            )

        return finish(
            "preserve",
            "Within natural tuning tolerance"
        )

    if expressive:

        return finish(
            "review",
            "Expressive pitch with possible offset"
        )

    if probability < 0.75:

        return finish(
            "review",
            "Insufficient confidence for correction"
        )

    if (
        temporal_status == "stable_offset"
        and 10 < abs(center) <= 25
        and abs(p) > 10
        and abs(f) > 10
        and abs(t) > 10
    ):

        result["suggested_correction_cents"] = round(
            -center, 3
        )

        return finish(
            "propose",
            "Consistent stable tuning deviation"
        )

    return finish(
        "review",
        "Deviation requires manual assessment"
    )


def index_samples(samples):

    index = {}

    for sample in samples:

        filename = sample.get("file")

        if not isinstance(filename, str) or not filename:

            raise ValueError("Invalid sample identity")

        if filename in index:

            raise ValueError(
                f"Duplicate sample: {filename}"
            )

        index[filename] = sample

    return index


def build_consensus_report(
    analysis,
    fine_samples,
    temporal_samples
):

    original = index_samples(
        analysis["samples"]
    )

    fine = index_samples(fine_samples)

    temporal = index_samples(temporal_samples)

    if not original:

        raise ValueError("Empty analysis")

    if (
        set(original) != set(fine)
        or set(original) != set(temporal)
    ):

        raise ValueError(
            "Reports contain different sample sets"
        )

    results = [
        assess_consensus(
            original[filename],
            fine[filename],
            temporal[filename]
        )
        for filename in sorted(original)
    ]

    return {
        "consensus_version": VERSION,
        "library": analysis.get("library"),
        "mode": "advisory",
        "summary": {
            "samples": len(results),
            "actions": dict(Counter(
                item["action"]
                for item in results
            )),
            "corrections_applied": 0
        },
        "samples": results
    }


def load_json(path):

    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def main():

    parser = argparse.ArgumentParser(
        description="SZM Tuning Consensus Engine"
    )

    parser.add_argument("analysis")
    parser.add_argument("--fine", required=True)
    parser.add_argument("--temporal", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    result = build_consensus_report(
        load_json(args.analysis),
        load_json(args.fine),
        load_json(args.temporal)
    )

    destination = Path(args.output)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with destination.open(
        "x", encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

    print("SZM CONSENSUS ENGINE", VERSION)
    print("=" * 65)

    for key, value in result["summary"].items():

        print(f"{key:24}: {value}")

    print("Mode:", result["mode"])
    print("Report:", destination.resolve())
    print("Audio files: unchanged")


if __name__ == "__main__":
    main()
