"""Explicit approval of proposed tuning corrections."""

import math

from copy import deepcopy


VERSION = "0.7.5"

VALID_ACTIONS = {
    "preserve",
    "preserve_expression",
    "propose",
    "review",
    "mandatory_review"
}


def prepare_approved_decisions(result, approved_files):
    """Prepare export decisions without changing analysis."""

    if result.get("mode") != "advisory":
        raise ValueError("Invalid tuning analysis mode")

    if result["integrity"]["valid"] is not True:
        raise ValueError("Invalid tuning analysis integrity")

    samples = result["samples"]

    if not samples:
        raise ValueError("Empty tuning analysis")

    if isinstance(approved_files, (str, bytes)):
        raise ValueError("Invalid approval selection")

    approved = list(approved_files)

    if any(
        not isinstance(name, str) or not name
        for name in approved
    ):
        raise ValueError("Invalid approved filename")

    selected = set(approved)

    if len(selected) != len(approved):
        raise ValueError("Duplicate approval")

    index = {}

    for sample in samples:

        filename = sample["file"]

        if filename in index:
            raise ValueError("Duplicate tuning decision")

        action = sample["action"]

        if action not in VALID_ACTIONS:
            raise ValueError("Unknown tuning decision")

        if action == "mandatory_review":
            raise ValueError("Unresolved root note conflict")

        midi = sample.get("mapped_midi")

        if (
            type(midi) is not int
            or not 0 <= midi <= 127
            or sample.get("reference_midi") != midi
        ):
            raise ValueError("Reference note mismatch")

        index[filename] = sample

    if set(index) != set(result["manifest"]["files"]):
        raise ValueError("Tuning manifest mismatch")

    if not selected:
        raise ValueError("No approved corrections")

    if not selected.issubset(index):
        raise ValueError("Unknown approved sample")

    decisions = []
    corrections = []

    for filename, original in index.items():

        decision = deepcopy(original)

        decision["applied_correction_cents"] = 0

        if filename in selected:

            if original["action"] != "propose":
                raise ValueError(
                    "Only proposed corrections can be approved"
                )

            cents = original.get(
                "suggested_correction_cents"
            )

            if (
                type(cents) not in (int, float)
                or not math.isfinite(cents)
                or not 0 < abs(cents) <= 25
            ):
                raise ValueError("Invalid correction")

            corrections.append({
                "file": filename,
                "reference_midi": original["reference_midi"],
                "correction_cents": cents
            })

        elif original["action"] == "propose":

            decision["action"] = "preserve"
            decision["suggested_correction_cents"] = 0
            decision["reason"] = "Correction not approved"

        decisions.append(decision)

    return {
        "approval_version": VERSION,
        "decisions": decisions,
        "approved_files": sorted(selected),
        "corrections": corrections,
        "summary": {
            "analyzed_samples": len(samples),
            "approved_corrections": len(corrections),
            "unapproved_proposals": sum(
                sample["action"] == "propose"
                and sample["file"] not in selected
                for sample in samples
            ),
            "corrections_applied": 0
        }
    }
