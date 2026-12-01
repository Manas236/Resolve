import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from resolve_pipeline.bundles import import_bundle, write_bundle
from resolve_pipeline.control import Pipeline
from tools import render_format_samples


class OfficeBatchTests(unittest.TestCase):
    def test_import_approval_gate_and_six_real_encodes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            state = root / "dashboard"
            pipeline = Pipeline(state, [])
            argv = ["samples", "--state", str(state), "--formats", "P", "L", "F4"]
            rows = {}
            for i in range(15):
                fmt = ("P", "L", "F4")[i % 3]
                text = ("One quiet afternoon " * 9 if fmt == "P" else "One quiet afternoon") + f" changed everything but the clock kept moving {i}."
                rows[str(i)] = dict(id=str(i), creator=str(i), speaker=str(i), text=text,
                                    formats=[fmt], split=text.index(" but"), theme="fixture",
                                    mood="reflective", energy=.4)
            with patch.object(sys, "argv", argv), patch("resolve_pipeline.quotes.genre_catalog", return_value=rows):
                output = io.StringIO()
                with self.assertRaises(SystemExit), redirect_stderr(output), redirect_stdout(output):
                    render_format_samples.main()
                self.assertEqual(pipeline.list_reels(), [])
                self.assertIn("0/15", output.getvalue())
                self.assertIn("Pending candidates: 15", output.getvalue())
                assets = []
                for i in range(6):
                    for kind, ext, signal in (("song","wav",f"sine=frequency={300+i}:duration=22"),
                                              ("clip","mp4",f"color=c=0x0000{40*i+10:02x}:s=1280x720:d=22:r=1")):
                        path = root / f"{i}.{ext}"
                        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",signal,
                                        "-threads","1",str(path)],check=True)
                        assets.append((path,dict(source=f"fixture:{kind}{i}",kind=kind,timestamp=0,duration=22,
                                            content="physical_training",vision={"mood":{"label":"training","intensity":.4}},
                                            music_tags={"mood":"reflective","energy":.4})))
                bundle = root / "office.zip"
                write_bundle(bundle, assets)
                self.assertTrue(import_bundle(pipeline,bundle))
                self.assertFalse(import_bundle(pipeline,bundle))
                for key in rows:
                    pipeline.set_quote_state(key, "active")
                self.assertEqual(render_format_samples.main(), 0)
                with sqlite3.connect(pipeline.database) as db:
                    self.assertEqual(db.execute("SELECT count(*),count(DISTINCT clip_id),count(DISTINCT song_id) FROM measured_reels").fetchone(), (6,6,6))
                self.assertEqual(len(pipeline.list_reels()),6)
                for reel, status, error in pipeline.list_reels():
                    self.assertEqual(status,"review",error)
                    self.assertGreater((state/f"{reel}.mp4").stat().st_size,0)
