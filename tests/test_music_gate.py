import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from resolve_pipeline import quotes
from resolve_pipeline.control import Pipeline
from resolve_pipeline.dashboard_view import review
from resolve_pipeline.speech_edit import match_distance, text_mood, song_tags


class MusicGate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.builder = Mock(generate_captions=True, gemini_key="")
        self.builder.format_requirements.return_value = dict.fromkeys(("P", "L", "F4", "F1"))
        self.pipe = Pipeline(self.root, [self.root/"clip.mp4"], reel_builder=self.builder)
        self.pipe._match_footage = Mock(return_value=(1, self.root/"clip.mp4", 0, "fixture"))
        self.quiet = dict(mood="reflective", energy=.36)
        self.loud = dict(mood="aggressive", energy=.94)
        self.song = self.root/"music.wav"
        self.song.touch()
        self.pipe.add_song(self.song)
        self.pipe.song_options = Mock(return_value=[(2, self.song, "Gym phonk", {}, self.loud)])
        text = "One quiet afternoon. " + "I remember the silence. " * 8
        row = dict(id="a", speaker="A", creator="a", formats=["L","P","F4"],
                   text=text, split=text.index(" I"), mood="defiant", energy=.85)
        bank = patch.object(quotes, "genre_catalog", return_value={"a": row})
        bank.start()
        self.addCleanup(bank.stop)
        self.pipe.set_quote_state("a", "active")

    def test_every_standard_text_format_stops_before_encoder_and_explains_why(self):
        for fmt in ("L", "P", "F4"):
            with self.subTest(fmt=fmt):
                reel, = self.pipe.make_now(1, fmt)
                decision = self.pipe.music_decisions()[reel]
                self.assertTrue(decision["blocked"])
                self.assertEqual(decision["mood"], "reflective")
                self.assertEqual(self.pipe.list_reels()[0][1], "failed")
                self.assertIsNone(self.pipe.reel_details()[0][5])
                self.assertFalse((self.root/f"{reel}.mp4").exists())
        self.builder.assert_not_called()
        html = review(self.pipe, lambda *args: "")
        for label in ("Text mood", "reflective", "Song mood", "No match", "Import quiet music"):
            self.assertIn(label, html)
        with sqlite3.connect(self.pipe.database) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM measured_reels").fetchone()[0], 0)

    def test_no_song_at_all_still_creates_visible_block(self):
        with sqlite3.connect(self.pipe.database) as db:
            db.execute("UPDATE library SET retired=1 WHERE kind='song'")
        self.pipe.song_options.return_value = []
        reel, = self.pipe.make_now(1, "L")
        self.assertTrue(self.pipe.music_decisions()[reel]["blocked"])
        self.builder.assert_not_called()

    def test_f1_callback_checks_actual_passage(self):
        voice = self.root/"speech.wav"
        voice.touch()
        self.pipe.add_speech(voice)
        def render(*args, **kwargs):
            kwargs["select_music"](self.quiet | {"transcript":"A quiet speech."})
            self.fail("must not reach encoding")
        self.builder.side_effect = render
        reel, = self.pipe.make_now(1,"F1")
        self.assertTrue(self.pipe.music_decisions()[reel]["blocked"])

    def test_reason_and_correct_cut_in_review(self):
        self.pipe.song_options.return_value.append((3, self.root/"soft.wav", "Piano & rain",
            dict(timestamp=105, duration=160, timestamp_method="youtube_replay"), self.quiet))
        reel, = self.pipe.make_now(1,"L")
        self.assertEqual(self.builder.call_args.kwargs["starts"][1], 105)
        self.assertEqual(self.pipe.music_decisions()[reel]["song"], "Piano & rain")
        html = review(self.pipe, lambda *args: "")
        self.assertIn("Piano &amp; rain", html)
        self.assertIn("Same mood, energy gap", html)

    def test_eligibility_before_distance_even_for_mistagged_phonk(self):
        for mood in ("reflective", "melancholic", "calm resolve", "grief-to-strength"):
            for energy in (0, .4, .94):
                for music in (self.loud, dict(mood=mood,energy=.94), {}, dict(mood=mood,energy=True)):
                    self.assertIsNone(match_distance(dict(mood=mood,energy=energy), music))
        self.assertIsNotNone(match_distance(dict(mood="defiant",energy=.8), self.loud))
        self.assertIsNone(match_distance(dict(mood="defiant",energy=.8,extended=True), self.loud))
        self.assertIsNone(match_distance(self.quiet, dict(mood="defiant",energy=.36)))

    def test_classifier_and_audio_veto(self):
        with patch("resolve_pipeline.speech_edit.gemini_json", return_value=self.loud):
            self.assertEqual(text_mood("I refused to say goodbye. I still miss her.", "key")["mood"],"melancholic")
        self.assertEqual(text_mood("I refuse to back down.", "")["mood"], "defiant")
        import numpy as np
        with patch("resolve_pipeline.speech_edit.decode_speech",return_value=np.ones(32000)) as decode, \
                patch("librosa.beat.beat_track",return_value=(160, [])):
            tags = song_tags(self.song, "sad phonk slowed", start=105)
            decode.assert_called_once_with(self.song, limit=25, start=105)
            self.assertIsNone(match_distance(self.quiet,tags))

    def test_five_proof_slots_require_approved_distinct_creators_and_compatible_songs(self):
        from resolve_pipeline.sample_batch import inspect_batch, PROOF_SLOTS
        rows = {}
        options = []
        with sqlite3.connect(self.pipe.database) as db:
            for i,slot in enumerate(PROOF_SLOTS):
                quiet = slot == "quiet"
                text = "I remember the quiet." if quiet else "I refuse to back down."
                rows[str(i)] = dict(id=str(i), creator=str(i), text=text, formats=["L"])
                for kind in ("clip","song"):
                    path = self.root/f"{i}.{kind}"
                    path.touch()
                    db.execute("INSERT INTO library(path,kind) VALUES(?,?)", (str(path),kind))
                options.append((i,path,slot,{},self.quiet if quiet else self.loud))
        with patch.object(quotes,"genre_catalog",return_value=rows):
            for key in rows:
                self.pipe.set_quote_state(key,"active")
            self.pipe.song_options.return_value = options[:-1]
            self.assertIn("No complete music assignment",str(inspect_batch(self.pipe,PROOF_SLOTS,imported=False)[1]))
            self.pipe.song_options.return_value = options
            _, issues, plan = inspect_batch(self.pipe,PROOF_SLOTS,imported=False)
            self.assertFalse(issues)
            self.assertEqual(len({q["reserved_song"] for q in plan}),5)
            for slot,q in zip(PROOF_SLOTS,plan):
                self.assertEqual(q["mood"], "reflective" if slot == "quiet" else "defiant")
                self.assertEqual(q["proof_format"], "L")
                self.assertEqual(options[q["reserved_song"]][2], slot)
