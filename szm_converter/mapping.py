"""
SZM Library Converter
Instrument Mapping Engine v0.1.3.
"""

import argparse
import json
from collections import defaultdict, Counter
from pathlib import Path

from szm_converter.safety import validate_new_destination


VERSION = "0.1.3"

LAYER_ORDER = ["low", "medium", "high"]


def velocity_ranges(layers):
    """Propose equally distributed MIDI velocity ranges."""
    count = len(layers)

    if not count:
        return {}

    return {
        layer: (
            1 + (i * 127) // count,
            ((i + 1) * 127) // count
        )
        for i, layer in enumerate(layers)
    }


def build_mapping(report, policy="strict"):

    if policy not in {"strict", "prefer-ndx"}:
        raise ValueError("Unknown selection policy")

    groups = defaultdict(list)
    review = []
    alternatives = []
    zones = []

    for sample in report["samples"]:

        midi = sample.get("acoustic_midi")
        layer = sample.get("layer_candidate")

        if (
            sample.get("pitch_status") != "stable_candidate"
            or not isinstance(midi, int)
            or not 0 <= midi <= 127
        ):
            review.append({
                "file": sample["file"],
                "reason": "unreliable_pitch"
            })
            continue

        if sample.get("pitch_class_agreement") is False:
            review.append({
                "file": sample["file"],
                "reason": "pitch_class_disagreement"
            })
            continue

        if layer not in LAYER_ORDER:
            review.append({
                "file": sample["file"],
                "reason": "unknown_velocity_layer"
            })
            continue

        groups[(midi, layer)].append(sample)

    layers = [
        layer for layer in LAYER_ORDER
        if any(key[1] == layer for key in groups)
    ]

    velocities = velocity_ranges(layers)

    for (midi, layer), candidates in sorted(
        groups.items(),
        key=lambda item: (
            item[0][0],
            LAYER_ORDER.index(item[0][1])
        )
    ):

        selected = None
        reason = None

        if len(candidates) == 1:
            selected = candidates[0]
            reason = "unique_candidate"

        elif policy == "prefer-ndx":
            matched = [
                s for s in candidates
                if s.get("ndx_status") == "matched"
            ]

            if len(matched) == 1:
                selected = matched[0]
                reason = "unique_ndx_match"

        if selected is None:
            review.append({
                "root_note": midi,
                "layer": layer,
                "reason": "multiple_candidates",
                "files": [
                    s["file"] for s in candidates
                ]
            })
            continue

        for sample in candidates:
            if sample is not selected:
                alternatives.append({
                    "file": sample["file"],
                    "root_note": midi,
                    "layer": layer,
                    "selected_file": selected["file"],
                    "reason": "alternative_candidate"
                })

        lo_vel, hi_vel = velocities[layer]

        zones.append({
            "file": selected["file"],
            "root_note": midi,
            "lo_note": midi,
            "hi_note": midi,
            "layer": layer,
            "lo_vel": lo_vel,
            "hi_vel": hi_vel,
            "frequency_hz": selected.get("frequency_hz"),
            "estimated_tuning_cents": selected.get(
                "tuning_cents"
            ),
            "tune": 0.0,
            "start": 0,
            "loop_enabled": False,
            "selection_reason": reason
        })

    notes = sorted({
        zone["root_note"] for zone in zones
    })

    coverage = defaultdict(set)

    for zone in zones:
        coverage[zone["root_note"]].add(zone["layer"])

    incomplete = [
        {
            "root_note": midi,
            "missing_layers": [
                layer for layer in layers
                if layer not in coverage[midi]
            ]
        }
        for midi in sorted({key[0] for key in groups})
        if coverage[midi] != set(layers)
    ]

    missing_notes = (
        sorted(set(range(min(notes), max(notes) + 1))
               - set(notes))
        if notes else []
    )

    summary = {
        "source_samples": len(report["samples"]),
        "mapped_zones": len(zones),
        "alternative_samples": len(alternatives),
        "review_items": len(review),
        "unique_notes": len(notes),
        "midi_min": min(notes) if notes else None,
        "midi_max": max(notes) if notes else None,
        "missing_notes": missing_notes,
        "incomplete_notes": incomplete,
        "layers": layers,
        "zones_per_layer": dict(Counter(
            zone["layer"] for zone in zones
        )),
        "velocity_ranges": velocities
    }

    inventory = report.get("summary", {})

    complete_scan = (
        inventory.get("readable_samples")
        == len(report["samples"])
        and inventory.get("unreadable_samples") == 0
    )

    ready = bool(
        zones
        and complete_scan
        and not review
        and not incomplete
        and not missing_notes
    )

    return {
        "mapping_version": VERSION,
        "library": report.get("library", "Unknown"),
        "selection_policy": policy,
        "complete_scan": complete_scan,
        "status": (
            "ready_for_preview" if ready
            else "review_required"
        ),
        "summary": summary,
        "zones": zones,
        "alternatives": alternatives,
        "review": review
    }


def main():
    parser = argparse.ArgumentParser(
        description="SZM Instrument Mapping Engine"
    )

    parser.add_argument("analysis")

    parser.add_argument(
        "--policy",
        choices=["strict", "prefer-ndx"],
        default="strict"
    )

    parser.add_argument(
        "--output",
        default="reports/mapping.json"
    )

    args = parser.parse_args()

    source = Path(args.analysis).resolve()
    destination = validate_new_destination(args.output)

    if source == destination:
        parser.error("Cannot overwrite analysis report.")

    if destination.exists():
        parser.error("Output already exists.")

    report = json.loads(
        source.read_text(encoding="utf-8")
    )

    mapping = build_mapping(report, args.policy)

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    with destination.open("x", encoding="utf-8") as file:
        json.dump(
            mapping, file,
            indent=2, ensure_ascii=False
        )

    print()
    print("SZM MAPPING ENGINE", VERSION)
    print("=" * 65)
    print("Library:", mapping["library"])
    print("Policy:", mapping["selection_policy"])
    print("Complete scan:", mapping["complete_scan"])
    print("Status:", mapping["status"])
    print()

    for key, value in mapping["summary"].items():
        print(f"{key:25}: {value}")

    print()
    print("Mapping:", destination)
    print("Source audio files: unchanged")


if __name__ == "__main__":
    main()
