import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare
import workflow
import report


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.media = self.root / "定理.mkv"

    def run_mode(self, *args):
        with patch.object(sys, "argv", ["prepare", str(self.media), "--out", str(self.out), *args]), \
                patch.object(prepare, "extractor", return_value=None), \
                patch.object(prepare, "worker_python", return_value=None):
            prepare.main()
        return json.loads((self.out/"manifest.json").read_text(encoding="utf-8"))

    def test_flash_and_profile(self):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=128x96:r=25:d=1",
                        "-vf", "drawbox=color=white:t=fill:enable='eq(n,10)'", "-c:v", "ffv1", self.media],
                       check=True)
        m = self.run_mode("--mode", "deep")
        self.assertEqual(m["analysis"]["profile"], "math")
        self.assertIn(.4, [f["start"] for f in m["scene_frames"]])
        from PIL import Image
        with Image.open(next(f["path"] for f in m["scene_frames"] if f["start"] == .4)) as image:
            self.assertGreater(image.convert("L").getpixel((10, 10)), 200)

    def test_quick_cache(self):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=1", self.media], check=True)
        sub = self.media.with_suffix(".srt")
        sub.write_text("1\n00:00:00,100 --> 00:00:00,500\nHello\n")
        args = ["--mode", "quick", "--reuse"]
        with patch.object(prepare, "asr", side_effect=AssertionError("unnecessary ASR")):
            m = self.run_mode(*args)
            self.assertFalse(m["cache_hit"])
            with patch.object(prepare, "probe", side_effect=AssertionError("cache miss")):
                hit = self.run_mode(*args)
            self.assertTrue(hit["cache_hit"])
            self.assertNotEqual(m["run_id"], hit["run_id"])
            sub.write_text(sub.read_text().replace("Hello", "New subtitles"))
            self.assertFalse(self.run_mode(*args)["cache_hit"])
            (self.out / "evidence.json").unlink()
            self.assertFalse(self.run_mode(*args)["cache_hit"])

    def test_confidence_and_provenance(self):
        raw = json.dumps(workflow.evidence([dict(start=.5, end=1, text="example", flags=["low"])],
                                           [], [], 60)).encode()
        (self.root/"evidence.json").write_bytes(raw)
        (self.root/"manifest.json").write_text('{"title":"example"}')
        claim = dict(refs=["讲0"], claim="example", extraction="存疑", reason="audio", verdict="已证实")
        notes = dict(evidence_sha256=hashlib.sha256(raw).hexdigest(), claims=[claim])
        with self.assertRaises(ValueError):
            report.render(self.root, notes)
        claim.update(extraction="清晰")
        with self.assertRaises(ValueError):
            report.render(self.root, notes)
        claim.update(sources=[dict(url="https://example.org", title="example", checked="2026-12-16")])
        self.assertIn("00:01:00.500", report.render(self.root, notes))
        claim.update(refs=["讲404"])
        with self.assertRaises(ValueError):
            report.render(self.root, notes)
        notes.update(evidence_sha256="stale")
        with self.assertRaisesRegex(ValueError, "证据已变化"):
            report.render(self.root, notes)

    def test_plan(self):
        for mode in workflow.MODES:
            plan = workflow.plan(mode, "auto", "AI 日报", [], 301, 40)
            self.assertEqual(plan["profile"], "news")
            self.assertEqual(plan["windows"][-1], {"start": 340, "end": 341})
