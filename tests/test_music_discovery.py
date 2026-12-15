import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from resolve_pipeline.control import Pipeline
from tools import music_audit, pc_acquisition as pc, pc_discovery


class DiscoveryMusicTests(unittest.TestCase):
    def test_quiet_deficit_survives_full_library_and_weekly_cap(self):
        self.assertEqual(pc.song_goals(0, {"intense":20}), {"quiet":10, "intense":0})
        self.assertEqual(pc.song_goals(10), {"quiet":5, "intense":5})
        self.assertEqual(pc.song_goals(10, {"quiet":10,"intense":7}), {"quiet":0, "intense":3})

    def test_non_phonk_release_survives_empty_playlist_and_wrong_version(self):
        cfg = dict(spotify_playlists=["empty"], song_articles=[], training_pages=[], training_searches=[],
                   published_tracks=[["Piano", "Artist", "ambient"]])
        release = dict(id="abcdefghijk", title="Piano", channel="Artist - Topic", duration=90)
        hits = [dict(release, title="Piano remix"), dict(release, channel="Fan"), release]
        events = []
        result = pc_discovery.discover(cfg, [], set(), lambda _: "", lambda _: hits, events=events)
        self.assertEqual([x["genre"] for x in result], ["ambient"])
        self.assertEqual(events[0]["parsed_tracks"],0)
        self.assertEqual(events[-1]["result"],"matched")
        self.assertEqual(result[0]["discovered_via"],"seed_list")

    def test_seed_list_only_fills_in_after_live_feeds(self):
        entries = [dict(kind="song", source=f"s{i}", genre="ambient", discovered_via="seed_list") for i in range(2)]
        entries += [dict(kind="song", source="p1", genre="slowed reverb", discovered_via="playlist"),
                    dict(kind="song", source="p2", genre="phonk", discovered_via="playlist")]
        order = [e["source"] for e in pc_discovery.balanced_entries(entries)]
        self.assertEqual(order[-2:], ["s0", "s1"])

    def test_song_without_replay_gets_a_labelled_structural_cut_never_energy(self):
        verified = type("V", (), {"duration_seconds": 200})()
        item = dict(kind="song", source="https://youtu.be/abcdefghijk")
        with patch.object(pc, "probe_replay", return_value={"status":"none"}), \
                patch.object(pc, "acquire", return_value=Path("song.m4a")), \
                patch.object(pc, "verify_asset", return_value=verified), \
                patch.object(pc, "probe_energy") as energy:
            with patch.object(pc, "structural_cut", return_value=dict(
                    start_seconds=41.5, detail="main repeated section, first full statement", repeat_score=.3)):
                _, meta, _ = pc.checked_asset(item, None)
            self.assertEqual((meta["timestamp_method"], meta["timestamp"]), ("structural_section", 41.5))
            self.assertEqual((meta["cut_detail"], meta["replay_status"]),
                             ("main repeated section, first full statement", "none"))
            with patch.object(pc, "structural_cut", return_value=None):
                with self.assertRaisesRegex(ValueError, "no_defensible_cut"):
                    pc.checked_asset(item, None)
            energy.assert_not_called()

    def test_weekly_batch_counts_measured_families_and_reports_skips(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = root/"sources.json"
            sources.write_text("{}")
            output = root/"weekly.zip"
            entries = [dict(kind="song",source=f"song{i}",genre="slowed reverb") for i in range(3)]
            def acquire(item, folder):
                path = folder/"song.mp3"
                path.write_bytes(b"fixture")
                return path, dict(item, timestamp_method="youtube_replay",timestamp=105,duration=145,download_route="fixture"), {}
            high = dict(mood="defiant",energy=.8)
            low = dict(mood="reflective",energy=.35)
            with patch.object(pc_discovery,"discover",return_value=entries), \
                    patch.object(pc,"checked_asset",side_effect=acquire), \
                    patch.object(pc,"song_tags",side_effect=[high,high,low]):
                pc.refresh(None,output,root/".env",False,{"song":2},.65,sources)
            report = json.loads(output.with_suffix(".discovery.json").read_text())
            self.assertEqual(report["accepted"],{"song":2,"intense":1,"quiet":1})
            self.assertEqual(report["candidates"][1]["error"],"family_already_full")
            self.assertEqual(report["shortfall"],{"quiet":0,"intense":0})

    def test_remeasure_legacy_imports_and_exclude_unverified_from_usable_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pipe = Pipeline(root, [])
            with sqlite3.connect(pipe.database) as db:
                for index,method in enumerate(("audio_energy","youtube_replay")):
                    path = root/f"{index}.mp3"
                    path.touch()
                    meta = dict(timestamp=112,duration=180,genre="phonk",timestamp_method=method,
                                music_tags=dict(mood="reflective",energy=.35))
                    db.execute("INSERT INTO library(path,kind) VALUES(?,'song')",(str(path),))
                    db.execute("INSERT INTO imported_media VALUES(?,'song',?)",(str(path),json.dumps(meta)))
            with patch("resolve_pipeline.control.song_tags",return_value=dict(mood="defiant",energy=.8)) as tags:
                report = music_audit.inventory(pipe)
                with sqlite3.connect(pipe.database) as db:
                    self.assertEqual(len(pipe.song_options(db, True)),1)
                self.assertEqual(tags.call_count,2)
                self.assertEqual(tags.call_args.kwargs["start"],112)
                self.assertEqual(report["stored"],{"reflective / low":2})
                self.assertEqual(report["measured"],{"defiant / high":2})
                self.assertEqual(report["eligible"],{"defiant / high":1})
                self.assertEqual(report["status"],{"no usable cut":1,"intense":1})
