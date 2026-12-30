import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from edit import selected_stills
from story import prepare


class SelectionTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.library = self.root / "index.json"

    def asset(self, name, *labels):
        path = self.root / name
        path.write_text(name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        row = {"path": str(path), "sha256": digest, "id": digest[:16], "kind": "image",
               "samples": [{"contrast": 100, "labels": tag, "thumbnail": f"{i}.jpg"}
                           for i, tag in enumerate(labels)]}
        if name.endswith(".mp4"):
            row.update(kind="video", frames=len(labels) * 12)
            for i, sample in enumerate(row["samples"]):
                sample["frame"] = i * 12
        return row

    def plan(self, brief, *assets, footage=None):
        self.library.write_text(json.dumps({"assets": assets}))
        return prepare("示例\n" + brief, None, None, self.root / "out", footage, library=self.library)

    def test_video_reordered_and_no_overlap(self):
        asset = self.asset("a.mp4", *([{"moon": .8}] * 4 + [{"train": .9}] * 4))
        shots, plan = self.plan("列车。月亮。列车。", asset)
        self.assertEqual([(r["in"], r["out"]) for r in plan["video"][:2]], [(48, 96), (0, 48)])
        self.assertEqual(shots[2]["missing"], "shot-03.png")

    def test_avoid_single_frame_match_short_or_flat(self):
        flash = self.asset("a.mp4", {"cup": .99}, {}, {}, {})
        short = self.asset("b.mp4", {"cup": .9})
        flat = self.asset("c.png", {"cup": 1})
        flat["samples"][0]["contrast"] = 0
        shots, _ = self.plan("杯子。", flash, short, flat)
        self.assertIn("missing", shots[0])

    def test_reserve_unique_candidate(self):
        only = self.asset("01.png", {"window": .9, "cup": .8})
        other = self.asset("02.png", {"window": .6})
        shots, _ = self.plan("窗边。杯子。", only, other)
        self.assertEqual([s["image"] for s in shots], [other["path"], only["path"]])

    def test_locked_and_real_and_unmatched(self):
        asset = self.asset("image.png", {"cup": .9})
        for i in ("01", "02"):
            (self.root / f"shot-{i}.png").touch()
        shots, _ = self.plan("杯子。\n[real]杯子。\n[visual:violin]一段独奏。", asset, footage=self.root)
        self.assertEqual(Path(shots[0]["image"]).name, "shot-01.png")
        report = json.loads((self.root / "out/production/selection.json").read_text())["shots"]
        self.assertEqual(report[1]["needed"], "shot-02.mp4")
        self.assertNotIn("prompt", report[1])
        self.assertIn("一段独奏", report[2]["prompt"])
        self.assertEqual(report[2]["tags"], ["violin"])

    def test_stale_media(self):
        asset = self.asset("a.png", {"cup": .9})
        Path(asset["path"]).write_text("changed")
        with self.assertRaisesRegex(RuntimeError, "重新建立索引"):
            self.plan("杯子。", asset)

    def test_incomplete_index(self):
        asset = self.asset("a.mp4", {"moon": .7})
        asset["frames"] = 60
        with self.assertRaisesRegex(RuntimeError, "抽帧索引"):
            self.plan("月亮。", asset)

    def test_correct_labels_and_reuse_a_crop(self):
        image = self.asset("a.png", {"grape": .8})
        tags = self.root / "a.png.tags.json"
        tags.write_text(json.dumps({"sha256": image["sha256"], "tags": ["fox_nut"]}))
        shots, _ = self.plan("手剥鸡头米。", image)
        self.assertEqual(shots[0]["image"], image["path"])
        report = self.root / "out/production/selection.json"
        self.assertIn("review", json.loads(report.read_text(encoding="utf-8"))["shots"][0])
        video = [{"id": "U01"}, {"id": "U01"}]
        self.assertEqual(selected_stills(report, video), {"U01": self.root / "a.png"})
        with self.assertRaisesRegex(RuntimeError, "编号"):
            selected_stills(report, [{"id": "U02"}])
        (self.root / "a.png").write_bytes(b"replacement")
        with self.assertRaisesRegex(RuntimeError, "更改"):
            selected_stills(report, video)

    def test_review_belongs_to_content(self):
        image = self.asset("a.png", {"grape": .8})
        (self.root / "a.png.tags.json").write_text(json.dumps({"sha256": "wrong", "tags": ["fox_nut"]}))
        with self.assertRaisesRegex(RuntimeError, "复核标签"):
            self.plan("鸡头米。", image)

    def test_style_directs_missing_shots_only(self):
        for style, hint in [("travel", "大远景"), ("event", "全景"),
                            ("product", "轮廓"), ("documentary", "环境与人物")]:
            folder = self.root / style
            shots, _ = prepare("清晨\n[visual]街边。\n[real]开门。", None, None, folder, style=style)
            rows = json.loads((folder / "production/selection.json").read_text(encoding="utf-8"))["shots"]
            self.assertIn(hint, rows[0]["prompt"])
            self.assertEqual(shots[0]["style"], style)
            self.assertNotIn("prompt", rows[1])
