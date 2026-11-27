"""Non-destructive Decent Sampler tuning export."""

import math
import xml.etree.ElementTree as ET

from pathlib import Path

from .integrity import verify_manifest


VERSION = "0.3.6"


def export_tuned(
    preset,
    destination,
    manifest,
    decisions,
    *,
    approved=False
):

    if approved is not True:
        raise ValueError("Explicit approval required")

    preset = Path(preset).resolve()
    destination = Path(destination).absolute()

    if destination.exists():
        raise FileExistsError(destination)

    if destination.parent.resolve() != preset.parent:
        raise ValueError("Presets must share directory")

    root_dir = preset.parent

    integrity = verify_manifest(root_dir, manifest)

    if not integrity["valid"]:
        raise ValueError("Sample integrity check failed")

    tree = ET.parse(preset)
    root = tree.getroot()

    if root.tag != "DecentSampler":
        raise ValueError("Invalid preset")

    index = {}

    for decision in decisions:

        filename = decision["file"]

        if filename in index:
            raise ValueError("Duplicate decision")

        index[filename] = decision

    samples = root.findall(".//sample")

    if not samples:
        raise ValueError("Empty preset")

    corrections = 0

    for sample in samples:

        filename = sample.attrib["path"]

        if filename not in manifest["files"]:
            raise ValueError("Missing sample fingerprint")

        if filename not in index:
            raise ValueError("Missing tuning decision")

        decision = index[filename]

        if int(sample.attrib["rootNote"]) != (
            decision["reference_midi"]
        ):
            raise ValueError("Root note mismatch")

        action = decision["action"]

        if action not in {
            "preserve",
            "preserve_expression",
            "propose",
            "review",
            "mandatory_review"
        }:
            raise ValueError("Unknown decision")

        if action == "mandatory_review":
            raise ValueError("Unresolved root note conflict")

        if action != "propose":
            continue

        cents = decision["suggested_correction_cents"]

        if (
            type(cents) not in (int, float)
            or not math.isfinite(cents)
            or not 0 < abs(cents) <= 25
        ):
            raise ValueError("Invalid correction")

        existing = float(
            sample.get("tuning", "0")
        )

        if existing != 0:
            raise ValueError("Existing tuning is not zero")

        sample.set(
            "tuning",
            f"{cents / 100:.6f}"
        )

        corrections += 1

    ET.indent(tree, space="  ")

    if not verify_manifest(root_dir, manifest)["valid"]:
        raise ValueError("Samples changed during export")

    with destination.open("xb") as file:

        try:
            tree.write(
                file,
                encoding="utf-8",
                xml_declaration=True
            )
        except Exception:
            file.close()
            destination.unlink()
            raise

    return {
        "tuning_export_version": VERSION,
        "zones": len(samples),
        "corrections": corrections,
        "preset": str(destination)
    }
