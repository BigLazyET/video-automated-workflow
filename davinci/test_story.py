import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from edit import validate
from story import captions, prepare, storyboard, timing


class StoryTest(unittest.TestCase):
    def test_letter(self):
        text = (Path(__file__).parent / "examples/letter.txt").read_text(encoding="utf-8")
        title, shots = storyboard(text)
        self.assertEqual(title, "海上来信")
        self.assertEqual([s["scene"] for s in shots], ["moon", "beacon", "boat", "dawn"])
        for shot in shots:
            cues = list(captions(shot["text"], 4, 92))
            self.assertTrue(all(0 < len(c["text"]) <= 9 for c in cues))
            self.assertEqual("".join(c["text"] for c in cues), shot["text"].replace("|", ""))
            self.assertEqual((cues[0]["start"], cues[-1]["end"]), (4, 92))

    def test_plain_text_and_existing_clip(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "shot-02.mp4").touch()
            shots, plan = prepare("风景\n[moon]云层散开。天亮了。", None, None, root / "new", root)
            self.assertEqual([s["scene"] for s in shots], ["moon", "moon"])
            self.assertNotIn("source", shots[0])
            self.assertEqual(plan["audio"], [])
            (root / "new/shot-01.mp4").touch()
            paths, tracks, _ = validate(plan, root / "new")
            self.assertEqual(paths["shot-02"], (root / "shot-02.mp4").resolve())
            self.assertEqual(len(tracks["V1"]), 2)

    def test_continuous_voice(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            voice = root / "voice.wav"
            brief = "远方\n山在|远方。\n[dawn]天亮了。"
            with wave.open(str(voice), "wb") as wav:
                wav.setparams((1, 2, 48000, 0, "NONE", ""))
                wav.writeframes(b"\x10\x00" * 144000)
            with self.assertRaisesRegex(RuntimeError, "--srt"):
                prepare(brief, voice, None, root / "new")
            source = ("1\n00:00:00,125 --> 00:00:01,000\n山在\n\n"
                      "2\n00:00:01,000 --> 00:00:02,000\n远方\n\n"
                      "3\n00:00:02,000 --> 00:00:02,950\n天亮了\n")
            voice.with_suffix(".srt").write_bytes(source.replace("\n", "\r\n").encode("utf-8-sig"))
            shots, plan = prepare(brief, voice, None, root / "new")
            self.assertEqual([s["frames"] for s in shots], [48, 24])
            self.assertEqual(shots[1]["utterance"], "U02")
            self.assertEqual(plan["audio"], [{"track": "A1", "asset": "voice", "in": 0, "out": 72, "at": 0}])
            prod = root / "new/production"
            self.assertEqual((prod / "narration.txt").read_text(encoding="utf-8"), "山在远方。天亮了。\n")
            self.assertEqual((prod / "narration.srt").read_text(encoding="utf-8"), source)

    def test_reviewed_letter(self):
        path = Path(__file__).parent / "examples/letter-v2.txt"
        _, shots = storyboard(path.read_text(encoding="utf-8"))
        cuts, cues = timing(shots, 312, path.with_suffix(".srt").read_text(encoding="utf-8"))
        self.assertEqual(cuts, [0, 67, 151, 236, 312])
        self.assertEqual(len(cues), 7)
        self.assertEqual(cues[3]["start"], cues[2]["end"])

    def test_bad_timing(self):
        _, shots = storyboard("远方\n山。海。")
        source = "1\n00:00:00,000 --> 00:00:01,000\n山\n\n2\n00:00:01,000 --> 00:00:02,000\n海"
        for bad in ("", source[:-1], source.replace("山", "山海"), source.replace("海", "水"),
                    source.replace("02,000", "02,001"), source.replace("01,000\n山", "01,001\n山"),
                    source.replace("01,000\n山", "00,001\n山"), source.replace("02,000", "62,000")):
            with self.subTest(srt=bad), self.assertRaises(RuntimeError):
                timing(shots, 48, bad)

    def test_bad_input(self):
        for text in ("", "只有片名", "测试\n[missing]文字"):
            with self.assertRaises(RuntimeError):
                storyboard(text)
