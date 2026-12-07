import io
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from resolve_pipeline.caption_style import line_boundaries, music_markers, styled_ass
from resolve_pipeline.control import Pipeline
from resolve_pipeline import dashboard_view
from resolve_pipeline.reel_text import checked_text, gemini_json
from resolve_pipeline.reels import LocalReelBuilder
from tools.pc_acquisition import check_deno


class ReelTextTests(unittest.TestCase):
    def test_only_creator_formats_carry_on_screen_text(self):
        for format_id in ("F1", "F2", "F3"):
            with self.assertRaisesRegex(ValueError, "speech captions only"):
                checked_text("Own the first rep", [], format_id)
        self.assertEqual(checked_text("Discipline is a quiet kind of self-respect you keep paying.", [], "L")["lines"], [])

    def test_gemini_key_travels_in_header_not_url(self):
        body = json.dumps({"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})
        with patch("resolve_pipeline.reel_text.urlopen", return_value=io.BytesIO(body.encode())) as api:
            self.assertEqual(gemini_json("fake-key", "prompt"), {})
            request = api.call_args.args[0]
            self.assertEqual(request.get_header("X-goog-api-key"), "fake-key")
            self.assertNotIn("fake-key", request.full_url)
        with patch("resolve_pipeline.reel_text.urlopen", side_effect=HTTPError("", 429, "", {}, None)):
            self.assertIsNone(gemini_json("key", "prompt"))

    def test_retired_formats_cannot_be_queued(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            pipeline = Pipeline(root / "state", [root / "clip.mp4"], reel_builder=LocalReelBuilder(generate_captions=True))
            for format_id in ("F2", "F3"):
                with self.assertRaisesRegex(ValueError, "Retired"):
                    pipeline.enqueue(1, format_id)
            def form(action, fields, label):
                return f'<form action="/{action}">{fields}<button>{label}</button></form>'
            html = dashboard_view.settings(pipeline, form, "UTC")
            self.assertIn('name="caption_preset"', html)
            self.assertNotIn("kokoro_voice", html)

    def test_deno_preflight_rejects_old_binary(self):
        with patch("tools.pc_acquisition.subprocess.run", return_value=Mock(stdout="deno 2.2.9")):
            with self.assertRaisesRegex(ValueError, "Deno 2.3"):
                check_deno()
        with patch("tools.pc_acquisition.subprocess.run", return_value=Mock(stdout="deno 2.3.0")):
            check_deno()


class CaptionStyleTests(unittest.TestCase):
    def test_line_changes_follow_onsets_and_style_contains_pop_and_accent(self):
        markers = [(1550, 1), (8540, 2), (15000, 1)]
        self.assertEqual(line_boundaries(markers, 3, 22000), [1550, 8540, 15000, 22000])
        style = styled_ass("Quiet first rep", ["Keep your balance", "Stand up straight", "Reset between sets"],
                           (), "montserrat", 22000, markers)
        self.assertIn("0:00:08.54", style)
        self.assertIn("Resolve Montserrat Black", style)
        self.assertIn(r"\pos(540,1210)", style)
        self.assertIn(r"\t(0,85,", style)
        self.assertIn("BALANCE{", style)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_sustained_tone_marker_detection_survives_full_reveal(self):
        with TemporaryDirectory() as folder:
            track = Path(folder) / "fixture track.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "sine=d=40", str(track)], check=True)
            markers = music_markers(track, 0, 15)
            self.assertTrue(all(0 <= when <= 15000 for when, _ in markers))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_detects_markers_from_fixture_audio(self):
        with TemporaryDirectory() as folder:
            track = Path(folder) / "pulse.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            r"aevalsrc=0.7*sin(2*PI*70*t)*exp(-25*mod(t\,0.5)):s=22050:d=7",
                            str(track)], check=True)
            markers = music_markers(track, 1, 5)
            self.assertTrue(any(abs(when - 2000) < 150 for when, _ in markers))
            self.assertTrue(all(when >= 0 for when, _ in markers))


class ReviewPassFixTests(unittest.TestCase):
    def test_genre_bank_does_not_depend_on_launch_folder(self):
        import os
        from resolve_pipeline import quotes
        repo = Path(quotes.__file__).resolve().parents[1]
        with TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=False):
            os.environ.pop("RESOLVE_GENRE_BANK", None)
            seen = []
            real_is_file = Path.is_file
            def spy(path):
                seen.append(path)
                return False
            cwd = os.getcwd()
            os.chdir(folder)
            try:
                with patch.object(Path, "is_file", spy):
                    quotes.genre_catalog()
            finally:
                os.chdir(cwd)
            self.assertTrue(seen and all(path.is_absolute() and repo in path.parents for path in seen))

    def test_ytdlp_upgrade_failure_does_not_stop_refresh(self):
        import os
        from tools import pc_acquisition
        with patch.dict(os.environ, {"RESOLVE_SKIP_YTDLP_UPDATE": "0"}), \
             patch("tools.pc_acquisition.subprocess.run", return_value=Mock(returncode=1, stderr="offline")) as run:
            pc_acquisition.update_ytdlp()
        self.assertIn("--upgrade", run.call_args.args[0])
        with patch.dict(os.environ, {"RESOLVE_SKIP_YTDLP_UPDATE": "1"}), \
             patch("tools.pc_acquisition.subprocess.run") as run:
            pc_acquisition.update_ytdlp()
        run.assert_not_called()
