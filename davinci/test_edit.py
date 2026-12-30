"""Offline checks. Run with python3 -m unittest discover -s davinci."""
import json
import unittest
from pathlib import Path

from edit import timestamp, validate

BASE = Path(__file__).parent / "examples"


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((BASE / "dawn.plan.json").read_text(encoding="utf-8"))
        # Path checks need files, not media decoding or a running Resolve.
        self.plan["assets"] = dict.fromkeys(self.plan["assets"], "dawn.plan.json")

    def test_multiple_tracks(self):
        self.plan["video"].reverse()
        _, tracks, cues = validate(self.plan, BASE)
        self.assertEqual(set(tracks), {"A1", "A2", "V1", "V2"})
        self.assertEqual([r["at"] for r in tracks["V1"]], [0, 54])
        self.assertEqual(timestamp(cues[-1]["end"]), "00:00:05,250")
        self.assertEqual(timestamp(1), "00:00:00,042")

    def test_reject_unsafe_edits(self):
        for group, i, key, value in [
            ("video", 1, "at", 53), ("video", 1, "at", 55), ("video", 0, "in", -1),
            ("video", 0, "in", True), ("video", 2, "asset", "missing"),
            ("audio", 1, "track", "A1"), ("audio", 1, "out", 79),
            ("subtitles", 1, "start", 47), ("subtitles", 1, "end", 133)
        ]:
            with self.subTest(group=group, key=key, value=value):
                row = self.plan[group][i]
                old, row[key] = row[key], value
                with self.assertRaises(RuntimeError):
                    validate(self.plan, BASE)
                row[key] = old

    def test_example_does_not_execute(self):
        with self.assertRaisesRegex(RuntimeError, "示意"):
            validate({"example_only": True}, BASE)

    def test_directed_market(self):
        root = BASE / "fengmen"
        plan = json.loads((root / "market.json").read_text(encoding="utf-8"))
        _, tracks, _ = validate(plan, root, "Fengmen")
        self.assertEqual([len(tracks[k]) for k in ("V1", "A1", "A2", "A3")], [7, 1, 4, 4])
        self.assertEqual(tracks["V1"][-1]["out"], 576)
        with self.assertRaises(RuntimeError):
            validate(plan, root, "../Fengmen")
        plan["video"][2]["in"] += 1
        with self.assertRaisesRegex(RuntimeError, "原时间"):
            validate(plan, root, "Fengmen")
