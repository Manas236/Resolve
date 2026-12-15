import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from resolve_pipeline import genre_rank, quotes
from resolve_pipeline.control import Pipeline
from resolve_pipeline.dashboard_view import quotes_page
from resolve_pipeline.reels import render_reel
from resolve_pipeline.sample_batch import inspect_batch


class FollowupTests(unittest.TestCase):
    def test_ranking_is_advisory_and_handles_invalid_model_output(self):
        plain = "I kept saying yes to save the friendship but lost the time to see my friend."
        slogan = "I am unstoppable."
        self.assertGreater(genre_rank.heuristic(plain)[0], genre_rank.heuristic(slogan)[0])
        with patch.object(genre_rank, "gemini_json",return_value={
                "a":{"score":93,"reason":"Concrete reversal.\nEasy to read."},
                "b":{"score":101,"reason":"Out of range"}}):
            judged = genre_rank.judge({"a":plain,"b":slogan},"fake")
        self.assertEqual(judged[plain],(93,"Concrete reversal. Easy to read.","Gemini"))
        self.assertEqual(judged[slogan],genre_rank.heuristic(slogan))

    def test_sample_plan_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            builder = Mock(gemini_key="")
            builder.format_requirements.return_value = {"P":None,"L":None,"F4":None}
            pipeline = Pipeline(root,[],reel_builder=builder)
            with closing(sqlite3.connect(pipeline.database)) as db, db:
                for kind in ("clip","song"):
                    for index in range(6):
                        path = root/f"{kind}{index}"
                        path.touch()
                        db.execute("INSERT INTO library(path,kind) VALUES(?,?)",(str(path),kind))
            rows = {}
            for index, fmt in enumerate(("P","L","F4")*2):
                text = "I kept waiting. " + ("word "*30 if fmt=="P" else "") + "But time kept moving."
                rows[str(index)] = dict(id=str(index),creator=str(index),formats=[fmt],text=text,
                            split=text.index("But"),mood="reflective",energy=.4,
                            speaker=str(index),source="fixture",url="https://example.org",theme="fixture")
            rows["5"]["creator"] = "0"
            with patch.object(quotes,"genre_catalog",return_value=rows):
                for key in rows:
                    pipeline.set_quote_state(key,"active")
                self.assertTrue(inspect_batch(pipeline,imported=False)[1])
                rows["5"]["creator"] = "5"
                # Empty files are not usable music, even for standard-duration reels.
                self.assertIn("No complete music assignment", str(inspect_batch(pipeline,imported=False)[1]))
                rows["0"]["text"] = "word "*105
                self.assertTrue(inspect_batch(pipeline,imported=False)[1])
                pipeline.set_quote_state("0","long")
                tags = {"mood":"aggressive","energy":1}
                songs = [(i,None,"fixture",{},tags) for i in range(6)]
                with patch.object(pipeline,"song_options",return_value=songs):
                    self.assertIn("No complete music assignment",str(inspect_batch(pipeline,imported=False)[1]))
                    tags.update(mood="reflective",energy=.4)
                    self.assertFalse(inspect_batch(pipeline,imported=False)[1])
                    rows["short"] = dict(rows["0"],id="short",text="word "*45)
                    pipeline.set_quote_state("short","active")
                    _, issues, plan = inspect_batch(pipeline,imported=False)
                    self.assertFalse(issues)
                    self.assertNotIn("0",[q["id"] for q in plan])
                    html = quotes_page(pipeline,lambda action,field,label:label,{})
                self.assertIn("Production posting bank",html)
                self.assertIn("6/15",html)
                self.assertIn("extended",html)
                self.assertIn("Genre",html)

    def test_f1_samples_assign_two_identified_speakers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            builder = Mock(gemini_key="")
            builder.format_requirements.return_value = {"F1":None}
            pipeline = Pipeline(root,[],reel_builder=builder)
            with closing(sqlite3.connect(pipeline.database)) as db, db:
                for index in range(2):
                    for kind in ("clip","song","speech"):
                        path = root/f"{kind}{index}"
                        path.touch()
                        db.execute("INSERT INTO library(path,kind) VALUES(?,?)",(str(path),kind))
                        db.execute("INSERT INTO imported_media VALUES(?,?,?)",
                                   (str(path),kind,json.dumps({"speaker":f"Speaker{index}"})))
            _,issues,plan = inspect_batch(pipeline,("F1","F1"))
            self.assertFalse(issues)
            self.assertEqual({q["creator"] for q in plan},{"speaker0","speaker1"})
            self.assertEqual(len({q["speech_source"] for q in plan}),2)

    def test_encoder_rejects_unapproved_long_before_opening_media(self):
        with self.assertRaisesRegex(ValueError,"Approve this text as long"):
            render_reel(Path("unused"),Path("unused"),Path("unused"),format_id="P",hook="word "*110)
