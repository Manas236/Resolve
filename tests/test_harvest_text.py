from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tools.harvest_text import clean, normalized, reserve_call, SCHEMA, Reader


class HarvestTests(unittest.TestCase):
    def test_seed_pages_share_quota_and_report_zero_yield(self):
        import io
        import json
        import os
        from contextlib import redirect_stdout
        from tools import harvest_text as h
        with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(":memory:") as db:
            root = Path(tmp)
            seeds = root / "seeds.json"
            seeds.write_text(json.dumps(["@one", "@two", "@empty"]))
            posts = root / "posts.json"
            posts.write_text(json.dumps([{"url":"https://www.instagram.com/p/abcdef12345",
                                          "handle":"third","views":"410K"}]))
            args = SimpleNamespace(root=root, seeds=seeds, posts=posts, daily=0, interval=1, misses=5,
                                   model="", per_creator=1)
            def listing(*args):
                target = args[-1]
                if target.startswith("ytsearch") or "@empty" in target:
                    return ""
                prefix = "1" if "@one" in target else "2"
                return "\n".join(json.dumps(dict(id=prefix*10+str(i), upload_date="20261201",
                        view_count=9000, channel_id="alias")) for i in range(3))
            def read(vid):
                return dict(text=f"An existing fixture {vid}.", english=True, confident=True,
                            scores=dict.fromkeys(h.AXES,5)), "fixture"
            output = io.StringIO()
            with patch.dict(os.environ, RESOLVE_GENRE_BANK=str(root / "bank.jsonl")), patch.object(
                    h,"ytdlp",side_effect=listing), patch.object(h,"images",side_effect=lambda vid,root:
                    [("thumbnail",vid)]), patch.object(h.Reader,"read",side_effect=read), redirect_stdout(output):
                h.run(args,db)
                result = json.loads(output.getvalue().splitlines()[-1])
                self.assertEqual(result["per_creator_this_run"], {"one":1, "two":1, "third":1, "empty":0})
                self.assertEqual(result,json.loads((root/"harvest-report.json").read_text()))
                self.assertIn("no recent posts in listing",result["creators"]["empty"]["reasons"])
                self.assertIn("per-creator cap reached",result["creators"]["one"]["reasons"])
                records = [json.loads(line) for line in (root/"bank.jsonl").read_text().splitlines()]
                pin = next(row for row in records if row["creator"] == "third")
                self.assertEqual((pin["source"],pin["url"],pin["observed_views"]),
                                 ("Instagram","https://www.instagram.com/p/abcdef12345","410K"))
                h.run(args,db)
                self.assertEqual(json.loads(output.getvalue().splitlines()[-1])["per_creator_this_run"],
                                 {"one":0, "two":0, "third":0, "empty":0})

    def test_login_wall_keeps_youtube_yield_and_reports_instagram(self):
        import io
        import json
        import os
        import subprocess
        from contextlib import redirect_stdout
        from tools import harvest_text as h
        with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(":memory:") as db:
            root = Path(tmp)
            seeds,posts = root/"pages.json",root/"posts.json"
            seeds.write_text('["@first"]')
            posts.write_text('[{"handle":"second","views":"400K","url":"https://www.instagram.com/p/abcdefghijk"}]')
            args = SimpleNamespace(root=root,seeds=seeds,posts=posts,daily=0,interval=1,misses=5,model="",per_creator=8)
            order = []
            def images(vid,root):
                order.append(vid)
                if vid.startswith("ig:"):
                    raise subprocess.CalledProcessError(1,"yt-dlp",stderr="rate-limit reached or login required")
                return [("thumbnail",vid)]
            listing = json.dumps(dict(id="abcdefghijk",uploader_id="first",upload_date="20261201",view_count=1000))
            with patch.dict(os.environ,RESOLVE_GENRE_BANK=str(root/"bank.jsonl")), patch.object(
                    h,"images",side_effect=images), patch.object(h,"ytdlp",side_effect=lambda *a:
                    "" if a[-1].startswith("ytsearch") else listing), patch.object(h.Reader,"read",return_value=(
                    dict(text="Existing fixture text.",english=True,confident=True,scores=dict.fromkeys(h.AXES,5)), "fixture")), redirect_stdout(io.StringIO()):
                h.run(args,db)
            report = json.loads((root/"harvest-report.json").read_text())["creators"]
            self.assertEqual(order,["abcdefghijk","ig:abcdefghijk"])
            self.assertEqual(report["first"]["new"],1)
            self.assertIn("fetch blocked / login wall or rate limit",report["second"]["reasons"])

    def test_shipped_seed_evidence_is_distinct_and_complete(self):
        import json
        from tools.harvest_text import ROOT
        pages = json.loads((ROOT/"tools/harvest_seeds.json").read_text())
        posts = json.loads((ROOT/"tools/harvest_posts.json").read_text())
        handles = [h.lstrip("@").casefold() for h in pages] + [row["handle"].casefold() for row in posts]
        self.assertEqual(len(handles), len(set(handles)))
        self.assertGreaterEqual(len(posts),15)
        for row in posts:
            self.assertRegex(row["url"], r"^https://www\.instagram\.com/p/[\w-]+$")
            self.assertTrue(all(row[field] for field in ("theme","evidence","views")))

    def test_literal_cleanup(self):
        self.assertEqual(clean("l cansee it .", ["I can see it."]), "I can see it.")
        self.assertEqual(clean("I might see it.", ["I can see it."]), "I might see it.")
        self.assertEqual(normalized("same, Text"), normalized("Same text."))

    def test_cap_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"checkpoint"
            db = sqlite3.connect(path)
            db.executescript(SCHEMA)
            self.assertTrue(reserve_call(db, 1, 0))
            db.execute("INSERT INTO videos(id,status) VALUES('done','accepted')")
            db.commit()
            db.close()
            db = sqlite3.connect(path)
            self.assertFalse(reserve_call(db, 1, 0))
            self.assertEqual(db.execute("SELECT count(*) FROM videos WHERE status='pending'").fetchone()[0], 0)
            db.close()

    def test_detection_skip(self):
        reader = Reader(None, SimpleNamespace(), [], "key")
        with patch("tools.harvest_text.detect", return_value=False):
            self.assertEqual(reader.read(None), (None, "no_text_region"))

    def test_image_detector(self):
        from PIL import Image, ImageDraw
        import numpy as np
        from tools.harvest_text import detect
        image = Image.new("RGB", (270,480))
        self.assertFalse(detect(np.asarray(image)))
        draw = ImageDraw.Draw(image)
        for y in (180,200,220):
            draw.text((32,y), "A centered block of text for this fixture.", fill="white")
        self.assertTrue(detect(np.asarray(image)))

    def test_capped_vision_uses_local_reader(self):
        from unittest.mock import Mock
        import sys
        from types import ModuleType
        fake_language = ModuleType("langdetect")
        fake_language.detect = lambda _: "en"
        fake_language.LangDetectException = ValueError
        text = "A short fixture."
        reader = Reader(None, SimpleNamespace(daily=1, interval=5), [text], "dummy")
        reader.ocr = Mock()
        reader.ocr.readtext.return_value = [(None, text, .99)]
        with patch.dict(sys.modules, langdetect=fake_language), patch("tools.harvest_text.detect", return_value=True), patch(
                "tools.harvest_text.reserve_call", return_value=False):
            data, path = reader.read(None)
        self.assertEqual((path, data["text"]), ("easyocr", text))

    def test_restart_after_first_candidate_committed(self):
        from tools import harvest_text as h
        import json
        import os
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as st:
            root = Path(tmp)
            seed = root/"seeds.json"
            seed.write_text("[]")
            bank = root/"candidates.jsonl"
            db = sqlite3.connect(root/"harvest.sqlite3")
            db.executescript(SCHEMA)
            db.execute("INSERT INTO channels(url,priority,done) VALUES('fixture',2,1)")
            db.executemany("INSERT INTO videos(id,channel,meta) VALUES(?,'fixture',?)", [
                (str(i), json.dumps(dict(uploader_id="tester", view_count=5, upload_date="20260101"))) for i in range(2)])
            db.commit()
            db.close()
            st.enter_context(patch.dict(os.environ,RESOLVE_GENRE_BANK=str(bank)))
            st.enter_context(patch("sys.argv", ["harvest","--root",tmp,"--seeds",str(seed)]))
            st.enter_context(patch.object(h,"discover",side_effect=lambda db,target,p:
                db.execute("UPDATE channels SET done=1 WHERE url=?",(target,))))
            st.enter_context(patch.object(h,"images", side_effect=lambda vid,root: [("thumbnail",vid)]))
            read = st.enter_context(patch.object(h.Reader,"read",side_effect=lambda i: (
                dict(text=f"Already recorded fixture {i}.",english=True,confident=True,scores=dict.fromkeys(h.AXES,4)), "fixture")))
            def interrupted(vid, root):
                if vid == "1":
                    raise KeyboardInterrupt()
                return [("thumbnail", vid)]
            with patch.object(h,"images",side_effect=interrupted), self.assertRaises(KeyboardInterrupt):
                h.main()
            with patch.object(h,"images",side_effect=lambda vid,root:[("thumbnail", vid)]):
                h.main()
            self.assertEqual(read.call_count,2)
            self.assertEqual(len(bank.read_text().splitlines()),2)
