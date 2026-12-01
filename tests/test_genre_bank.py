import unittest
from unittest.mock import patch

from resolve_pipeline import quotes
from resolve_pipeline.caption_style import quiet_ass


class GenreBankTests(unittest.TestCase):
    def test_threshold_and_approval(self):
        rows = {i: {"creator": str(i), "id": i} for i in range(15)}
        states = dict.fromkeys(rows,"active")
        self.assertFalse(quotes.production_bank(rows,states)[1])
        states[14] = "retired"
        self.assertTrue(quotes.production_bank(rows,states)[1])
        for i in range(15,20):
            rows[i] = {"creator":"0","id":i}
            states[i] = "long"
        self.assertIn("exceeds 20%", " ".join(quotes.production_bank(rows,states)[1]))

    def test_candidate_and_recent_creator_excluded(self):
        row = dict(id="1", creator="one", text="A fixture.", formats=["L"])
        with patch.object(quotes, "genre_catalog", return_value={"1": row}):
            for states, recent in [({}, []), ({"1": "active"}, ["one"])]:
                with self.assertRaises(ValueError):
                    quotes.select_genre("L", [], recent, states)
            self.assertEqual(quotes.select_genre("L", [], [], {"1": "active"})["hook"], row["text"])
        self.assertNotIn("invisible", quiet_ass("L", row["text"], [], [], 10000, speaker="invisible"))

    def test_source_paragraph_boundaries(self):
        from resolve_pipeline.caption_style import paragraph_layout
        from resolve_pipeline.poetry import reading_seconds
        for words in (25,26,35,115,116,175):
            text = "Read this. " + " ".join(["fixture"]*(words-3)) + " carefully."
            row = dict(id="fixture",creator="one",text=text,formats=["P"])
            with patch.object(quotes,"genre_catalog",return_value={"fixture":row}):
                if reading_seconds(text,"P") > 35:
                    with self.assertRaises(ValueError):
                        quotes.select_genre("P",[],[],{"fixture":"active"})
                chosen = quotes.select_genre("P",[],[],{"fixture":"long"})
                self.assertEqual(chosen["hook"],text)
                size, lines = paragraph_layout(text)
                self.assertGreater(size, 0)
                self.assertEqual(" ".join(lines), text)
        self.assertGreater(reading_seconds("word "*115,"P"),38)
