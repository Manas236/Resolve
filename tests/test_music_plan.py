from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from resolve_pipeline import dashboard_view, music_plan
from resolve_pipeline.control import Pipeline
from resolve_pipeline.speech_edit import TAG_VERSION
from tools import pc_acquisition as pc


class MusicPlanTests(unittest.TestCase):
    def test_targets_follow_the_text_mix(self):
        mix = Counter(quiet=8, intense=2)
        # 14 reels a week: 12 quiet, 3 intense. Rotation alone needs 6 songs.
        self.assertEqual(music_plan.weekly_need(mix), {"quiet": 12, "intense": 6})
        self.assertEqual(music_plan.targets(mix), {"quiet": 16, "intense": 6})
        self.assertEqual(music_plan.targets({}), {"quiet": 10, "intense": 10})
        self.assertEqual(music_plan.targets({"quiet": 5}), {"quiet": 20, "intense": 0})

    def test_shortfall_warning_names_the_family_and_numbers(self):
        warnings = music_plan.shortfalls(Counter(quiet=8, intense=2), {"quiet": 4, "intense": 6})
        self.assertEqual(len(warnings), 1)
        self.assertIn("Quiet music is short: 4 eligible songs, 12 needed", warnings[0])

    def test_acquisition_goals_use_the_mix(self):
        mix = Counter(quiet=8, intense=2)
        self.assertEqual(pc.song_goals(0, {"quiet": 3, "intense": 6}, mix), {"quiet": 13, "intense": 0})
        self.assertEqual(pc.song_goals(10, None, mix), {"quiet": 8, "intense": 2})

    def test_review_counts_only_measured_songs_with_a_usable_cut(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pipe = Pipeline(root, [])
            rows = [("youtube_replay", dict(mood="reflective", energy=.3)),
                    ("structural_section", dict(mood="melancholic", energy=.35)),
                    ("youtube_replay", None),
                    ("audio_energy", dict(mood="reflective", energy=.3))]
            with sqlite3.connect(pipe.database) as db:
                for index, (method, tags) in enumerate(rows):
                    path = root / f"{index}.mp3"
                    path.touch()
                    meta = dict(timestamp=60, duration=180, timestamp_method=method)
                    db.execute("INSERT INTO library(path,kind) VALUES(?,'song')", (str(path),))
                    db.execute("INSERT INTO imported_media VALUES(?,'song',?)", (str(path), json.dumps(meta)))
                    if tags:
                        db.execute("INSERT INTO song_moods VALUES(?,?,?)", (str(path), "x", json.dumps(
                            tags | {"start": 60, "version": TAG_VERSION})))
            counts = music_plan.cached_song_families(pipe.database)
            self.assertEqual(counts, Counter({"quiet": 2, "not measured yet": 1, "no usable cut": 1}))
            with patch.object(music_plan, "approved_text_mix", return_value=Counter(quiet=8, intense=2)):
                html = dashboard_view.music_plan_section(pipe)
            self.assertIn("Quiet: 2 eligible songs, need 12 for 7 days, library target 16", html)
            self.assertIn("Intense music is short: 0 eligible songs, 6 needed", html)
            self.assertIn("1 not measured yet", html)


if __name__ == "__main__":
    unittest.main()
