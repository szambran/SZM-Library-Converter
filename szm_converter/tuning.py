"""
SZM Library Converter v0.3.2.
Non-destructive tuning assessment.
"""

import argparse
import json
import math

from collections import Counter
from pathlib import Path


VERSION = "0.3.2"


def finite_number(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def assess_tuning(sample):

    result = {
        "file": sample.get("file"),
        "acoustic_midi": sample.get("acoustic_midi"),
        "estimated_cents": sample.get("tuning_cents"),
        "action": "unreliable",
        "suggested_correction_cents": 0.0,
        "applied_correction_cents": 0.0,
        "reason": None
    }

    if sample.get("pitch_status") != "stable_candidate":
        result["reason"] = "Unstable pitch"
        return result

    cents = sample.get("tuning_cents")
    spread = sample.get("pitch_spread_cents")
    probability = sample.get("voiced_probability")
    ratio = sample.get("voiced_ratio")
    midi = sample.get("acoustic_midi")

    if not all(
        finite_number(value)
        for value in (cents, spread, probability, ratio)
    ):
        result["reason"] = "Missing or invalid measurements"
        return result

    if type(midi) is not int or not 0 <= midi <= 127:
        result["reason"] = "Invalid acoustic MIDI note"
        return result

    if not 0 <= probability <= 1 or not 0 <= ratio <= 1:
        result["reason"] = "Invalid confidence values"
        return result

    if spread < 0:
        result["reason"] = "Invalid pitch spread"
        return result

    if probability < 0.75 or ratio < 0.80:
        result["reason"] = "Insufficient confidence"
        return result

    if sample.get("pitch_class_agreement") is False:
        result["action"] = "mandatory_review"
        result["reason"] = "Filename and acoustic pitch disagree"
        return result

    if abs(cents) > 50:
        result["action"] = "mandatory_review"
        result["reason"] = "Deviation exceeds half a semitone"
        return result

    deviation = abs(cents)

    if deviation <= 10:

        result["action"] = "preserve"
        result["reason"] = "Within natural tuning tolerance"

    elif spread > 30:

        result["action"] = "review"
        result["reason"] = "Variable pitch or possible vibrato"

    elif deviation <= 25:

        result["action"] = "propose"
        result["suggested_correction_cents"] = round(
            -cents, 2
        )
        result["reason"] = "Stable tuning deviation"

    elif deviation <= 45:

        result["action"] = "review"
        result["reason"] = "Significant tuning deviation"

    else:

        result["action"] = "mandatory_review"
        result["reason"] = "Possible root note ambiguity"

    return result


def build_tuning_report(report):

    samples = report.get("samples", [])

    results = [
        assess_tuning(sample)
        for sample in samples
    ]

    return {
        "tuning_version": VERSION,
        "library": report.get("library"),
        "reference_a4_hz": 440.0,
        "measurement_resolution_cents": 10.0,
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


def main():

    parser = argparse.ArgumentParser(
        description="SZM Tuning Assessment"
    )

    parser.add_argument("analysis")
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    args = parser.parse_args()

    report = json.loads(
        Path(args.analysis).read_text(
            encoding="utf-8"
        )
    )

    result = build_tuning_report(report)

    destination = Path(args.output)
    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("SZM TUNING ENGINE", VERSION)
    print("=" * 65)

    for key, value in result["summary"].items():
        print(f"{key:24}: {value}")

    print("Mode:", result["mode"])
    print("Report:", destination.resolve())
    print("Audio files: unchanged")


if __name__ == "__main__":
    main()
