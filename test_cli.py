import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import demo


class TestCLI(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        demo.build(self.root)

    def cli(self, *args, status=0):
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("cuewarp.py").resolve()),
                *args,
            ],
            check=False,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        if status == 2:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    anchor = "00:00:01,000=00:00:02,000"

    def test_preview_piecewise(self):
        data = self.cli(
            "clip.srt", "--anchor", self.anchor, "--anchor", "00:00:04,000=00:00:06,000"
        )
        self.assertTrue(data["preview"])
        self.assertEqual(data["changes"][0]["after"], "00:00:02,000 --> 00:00:04,000")
        self.assertTrue(data["changes"][1]["after"].endswith("07,000"))
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_write_once(self):
        args = ["clip.srt", "--anchor", self.anchor, "--output", "new.srt"]
        self.cli(*args)
        self.assertIn(b"00:00:03,500\r\nFirst", (self.root / "new.srt").read_bytes())
        self.cli(*args, status=2)

    def test_negative_rejected(self):
        self.cli(
            "clip.srt",
            "--anchor",
            "00:00:04,000=00:00:00,000",
            "--output",
            "bad.srt",
            status=2,
        )
        self.assertFalse((self.root / "bad.srt").exists())

    def test_reverse_rejected(self):
        self.cli(
            "clip.srt",
            "--anchor",
            self.anchor,
            "--anchor",
            "00:00:02,000=00:00:01,000",
            status=2,
        )

    def test_bad_arguments(self):
        self.cli(status=2)

    def test_three_stretch_points(self):
        data = self.cli(
            "clip.srt",
            "--anchor",
            "00:00:01,000=00:00:01,000",
            "--anchor",
            "00:00:04,000=00:00:07,000",
            "--anchor",
            "00:00:06,000=00:00:08,000",
        )
        self.assertEqual(data["changes"][0]["after"], "00:00:01,000 --> 00:00:04,000")
        self.assertEqual(data["changes"][1]["after"], "00:00:07,000 --> 00:00:07,500")
