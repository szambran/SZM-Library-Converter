import unittest

from szm_converter.mapping import (
    build_mapping,
    velocity_ranges
)


def sample(
    name,
    midi=60,
    layer="medium",
    ndx="not_available",
    status="stable_candidate"
):
    return {
        "file": name,
        "acoustic_midi": midi,
        "layer_candidate": layer,
        "ndx_status": ndx,
        "pitch_status": status,
        "pitch_class_agreement": True
    }


def report(samples):
    return {
        "library": "Synthetic Test",
        "samples": samples,
        "summary": {
            "readable_samples": len(samples),
            "unreadable_samples": 0
        }
    }


class TestMapping(unittest.TestCase):

    def test_one_layer(self):
        self.assertEqual(
            velocity_ranges(["medium"]),
            {"medium": (1, 127)}
        )

    def test_two_layers(self):
        self.assertEqual(
            velocity_ranges(["low", "high"]),
            {"low": (1, 63), "high": (64, 127)}
        )

    def test_three_layers(self):
        self.assertEqual(
            velocity_ranges(["low", "medium", "high"]),
            {
                "low": (1, 42),
                "medium": (43, 84),
                "high": (85, 127)
            }
        )

    def test_unique_candidate(self):
        result = build_mapping(
            report([sample("C4.wav")])
        )

        self.assertEqual(len(result["zones"]), 1)
        self.assertEqual(
            result["zones"][0]["root_note"], 60
        )
        self.assertEqual(
            result["status"], "ready_for_preview"
        )

    def test_strict_conflict(self):
        result = build_mapping(report([
            sample("C4.wav"),
            sample("C4-alt.wav")
        ]))

        self.assertEqual(len(result["zones"]), 0)
        self.assertEqual(len(result["review"]), 1)

    def test_ndx_selection(self):
        result = build_mapping(
            report([
                sample("C4.wav", ndx="unmatched"),
                sample("C4-alt.wav", ndx="matched")
            ]),
            policy="prefer-ndx"
        )

        self.assertEqual(
            result["zones"][0]["file"],
            "C4-alt.wav"
        )
        self.assertEqual(
            len(result["alternatives"]), 1
        )

    def test_uncertain_pitch(self):
        result = build_mapping(report([
            sample("unknown.wav", status="uncertain")
        ]))

        self.assertEqual(len(result["zones"]), 0)
        self.assertEqual(
            result["status"], "review_required"
        )

    def test_unknown_layer(self):
        result = build_mapping(report([
            sample("C4.wav", layer=None)
        ]))

        self.assertEqual(len(result["review"]), 1)

    def test_missing_note(self):
        result = build_mapping(report([
            sample("C4.wav", midi=60),
            sample("D4.wav", midi=62)
        ]))

        self.assertEqual(
            result["summary"]["missing_notes"], [61]
        )

    def test_incomplete_layers(self):
        result = build_mapping(report([
            sample("C4-low.wav", layer="low"),
            sample("C4-high.wav", layer="high"),
            sample("Csharp4-low.wav", midi=61,
                   layer="low")
        ]))

        self.assertEqual(
            result["summary"]["incomplete_notes"],
            [{
                "root_note": 61,
                "missing_layers": ["high"]
            }]
        )

    def test_partial_scan(self):
        data = report([sample("C4.wav")])
        data["summary"]["readable_samples"] = 2

        result = build_mapping(data)

        self.assertEqual(
            result["status"], "review_required"
        )


if __name__ == "__main__":
    unittest.main()
