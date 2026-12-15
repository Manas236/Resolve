"""Count actual dashboard songs and compare stored and current classifications."""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from resolve_pipeline import music_plan, quotes
from resolve_pipeline.config import read_env_file
from resolve_pipeline.control import Pipeline
from resolve_pipeline.reels import configured_builder
from resolve_pipeline.speech_edit import eligible_method, song_family, valid_tags


def distribution(rows):
    counts = Counter()
    for tags in rows:
        if not valid_tags(tags):
            counts["unknown"] += 1
            continue
        energy = tags["energy"]
        band = "low" if energy < .4 else "medium" if energy <= .6 else "high"
        counts[f"{tags['mood']} / {band}"] += 1
    return dict(sorted(counts.items()))


def inventory(pipeline):
    with closing(sqlite3.connect(pipeline.database)) as db:
        rows = db.execute("""
            SELECT l.id,l.path,m.metadata,s.tags FROM library l
            LEFT JOIN imported_media m USING(path) LEFT JOIN song_moods s USING(path)
            WHERE l.kind='song' AND l.retired=0 ORDER BY l.id""").fetchall()
        measured = {i: tags for i,_,_,_,tags in pipeline.song_options(db, False, include_unverified=True)}
    songs = []
    for identifier, path, raw, cached in rows:
        meta = json.loads(raw or "{}")
        previous = json.loads(cached) if cached else meta.get("music_tags")
        tags = measured.get(identifier)
        status = song_family(tags)
        if not Path(path).is_file():
            status = "missing"
        elif not raw:
            status = "preview only"
        elif not eligible_method(meta):
            status = "no usable cut"
        elif not status:
            status = "conflicting tags" if tags else "unmeasurable"
        songs.append(dict(id=identifier, title=meta.get("title", Path(path).stem),
                          source=meta.get("source"), pages=meta.get("source_pages", []),
                          genre=meta.get("genre", "unknown"), method=meta.get("timestamp_method"),
                          stored=previous, measured=tags, status=status))
    eligible = [s for s in songs if s["status"] in ("quiet","intense")]
    return {"active": len(songs), "stored": distribution(s["stored"] for s in songs),
            "measured": distribution(s["measured"] for s in songs),
            "eligible": distribution(s["measured"] for s in eligible),
            "status": dict(Counter(s["status"] for s in songs)),
            "genres": dict(Counter(s["genre"] for s in songs)), "songs": songs}


def approved_texts(pipeline):
    states = pipeline.quote_states()
    rows = []
    for key, q in quotes.genre_catalog().items():
        if states.get(key) not in quotes.APPROVED:
            continue
        tags = pipeline.classify_text(q)
        rows.append(dict(id=key, stored=q.get("mood"), **tags))
    families = Counter(music_plan.text_family(q) or "unclassified" for q in rows)
    return {"approved":len(rows), "families": dict(families), "family_targets": music_plan.targets(families),
            "classified":distribution(rows),
            "changed":[q for q in rows if q["stored"] != q["mood"]], "texts":rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--texts", action="store_true")
    args = parser.parse_args()
    if not (args.state / "reels.sqlite3").is_file():
        parser.error("Select the existing dashboard state directory.")
    builder = configured_builder(read_env_file(Path(".env")) | dict(os.environ))
    pipeline = Pipeline(args.state, [], reel_builder=builder)
    result = inventory(pipeline)
    if args.texts:
        result["text_audit"] = approved_texts(pipeline)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in {"songs","text_audit"}}, indent=2))


if __name__ == "__main__":
    main()
