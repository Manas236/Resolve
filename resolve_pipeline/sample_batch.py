"""Plan the complete office Review batch before inserting its first reel."""
from collections import Counter
from pathlib import Path
from contextlib import closing
import json
import sqlite3

from . import quotes
from .poetry import reading_seconds
from .speech_edit import music_distance

OFFICE_FORMATS = ("P", "L", "F4") * 2


def inspect_batch(pipeline, formats=OFFICE_FORMATS, *, imported=True):
    rows = quotes.genre_catalog()
    states = pipeline.quote_states()
    pending = sum(states.get(q["id"], "candidate") == "candidate" for q in rows.values())
    report = [f"Pending candidates: {pending}."]
    issues = []
    speech = []
    with closing(sqlite3.connect(pipeline.database)) as db:
        if "F1" in formats:
            for path, raw in db.execute("SELECT l.path,m.metadata FROM library l JOIN imported_media m USING(path) "
                                        "WHERE l.kind='speech' AND m.kind='speech' AND retired=0 ORDER BY pinned DESC,l.id"):
                meta = json.loads(raw)
                author = meta.get("speaker") or meta.get("creator")
                if author and Path(path).is_file():
                    speech.append({"creator":author.strip().lstrip("@").casefold(),"speech_source":path})
        history = [json.loads(raw or "{}") for raw, in db.execute(
            "SELECT video_text FROM reels WHERE status NOT IN ('queued','skipped','failed') ORDER BY id DESC LIMIT 200")]
        for kind, col, window in (("clip","clip_id",10), ("song","song_id",5)):
            assets = {i for i,path in db.execute("""
                SELECT l.id,l.path FROM library l LEFT JOIN imported_media m ON m.path=l.path AND m.kind=l.kind
                WHERE l.kind=? AND l.retired=0 AND (?=0 OR m.path IS NOT NULL)""",(kind,int(imported)))
                if Path(path).is_file()}
            recent = [i for i, in db.execute(f"SELECT {col} FROM measured_reels ORDER BY reel_id DESC LIMIT ?", (window,))]
            if kind == "song":
                recent_songs = recent
            report.append(f"Usable {kind}s: {len(assets)} (weekly target {30 if kind=='clip' else 20}).")
            shortage = 0
            for index in range(len(formats)):
                available = len(assets.difference(recent[:max(0,window-index)]))
                shortage = max(shortage, index + 1 - available)
            if shortage:
                issues.append(f"{len(formats)} slots: {kind} rotation needs {shortage} more distinct available {kind}(s).")
    excluded = {row.get("id") for row in history}
    pools = {}
    requirements = pipeline.format_requirements()
    for fmt, required in Counter(formats).items():
        requirement = requirements.get(fmt)
        if requirement:
            issues.append(f"{fmt}: {requirement}")
        if fmt == "F1":
            pools[fmt] = speech
            creators = len({row["creator"] for row in speech})
            report.append(f"F1: {creators} identified speech creators; {required} required.")
            if creators < required:
                issues.append(f"Import {required-creators} more speech creators with speaker or creator metadata.")
            continue
        pool = quotes.genre_choices(fmt, (), (), states, rows)
        pool.sort(key=lambda q: (reading_seconds(q["text"], fmt) > 25, q["id"] in excluded))
        pools[fmt] = pool
        creators = len({q["creator"] for q in pool})
        label = "natural reveals" if fmt == "F4" else "texts"
        pending_format = sum(fmt in q["formats"] and states.get(q["id"], "candidate") == "candidate" for q in rows.values())
        report.append(f"{fmt}: {pending_format} pending, {len(pool)} eligible approved {label}, need {max(0,required-len(pool))} more; "
                      f"{creators} distinct creators, need {max(0,required-creators)} more for this pair.")
        if len(pool) < required or creators < required:
            issues.append(report[-1])

    needed = len(formats)
    authors = {q["creator"] for pool in pools.values() for q in pool}
    report.append(f"Eligible sample creators {len(authors)}; {needed} distinct required.")
    if len(authors) < needed:
        issues.append(f"Need {needed-len(authors)} additional distinct approved sample creators.")


    song_pool = None
    def pair_music(batch):
        nonlocal song_pool
        if not any(q and "text" in q and reading_seconds(q["text"], fmt)>25 for q,fmt in zip(batch,formats)):
            return batch
        if song_pool is None:
            with closing(sqlite3.connect(pipeline.database)) as db:
                song_pool = pipeline.song_options(db, imported)
        options = []
        for index,q in enumerate(batch):
            blocked = recent_songs[:max(0,5-index)]
            extended = q and "text" in q and reading_seconds(q["text"],formats[index]) > 25
            distances = sorted((music_distance(q, tags) if q and "mood" in q else 0, identifier)
                               for identifier,_,_,_,tags in song_pool if identifier not in blocked)
            options.append([identifier for distance,identifier in distances if not extended or distance <= .25])
        owners = {}
        def place(slot, seen):
            for song in options[slot]:
                if song in seen:
                    continue
                seen.add(song)
                if song not in owners or place(owners[song], seen):
                    owners[song] = slot
                    return True
            return False
        if not all(place(slot,set()) for slot in sorted(range(len(batch)), key=lambda k:len(options[k]))):
            return None
        reserved = {slot:song for song,slot in owners.items()}
        return [dict(q or {},reserved_song=reserved[index]) for index,q in enumerate(batch)]

    def assign(index, authors, batch, allowance, extended_budget, check_music):
        if index == len(formats):
            return pair_music(batch) if check_music else batch
        fmt = formats[index]
        tried = set()
        for q in pools.get(fmt, [None]):
            extended = bool(q and "text" in q and reading_seconds(q["text"],fmt)>25)
            if extended > extended_budget or (q and q["creator"] in authors):
                continue
            if q:
                signature = (q["creator"],extended,q.get("mood"),q.get("energy"))
                if signature in tried:
                    continue
                tried.add(signature)
            if extended and check_music and pair_music(batch+[q]) is None:
                continue
            result = assign(index+1, authors | ({q["creator"]} if q else set()), batch+[q],
                            allowance, extended_budget-extended, check_music)
            if result is not None:
                return result
        if allowance:
            return assign(index+1,authors,batch+[None],allowance-1,extended_budget,check_music)
        return None

    plan = assign(0,set(),[],0,len(formats),False)
    if plan is not None and not issues:
        for budget in range(len(formats)+1):
            matched = assign(0,set(),[],0,budget,True)
            if matched is not None:
                plan = matched
                break
        else:
            issues.append("No complete music assignment. Approve a standard-length alternative or import a closer mood and energy match for extended text.")
    if plan is None:
        for more in range(1, len(formats)+1):
            example = assign(0,set(),[],more,len(formats),False)
            if example is not None:
                missing = Counter(fmt for fmt, q in zip(formats, example) if q is None)
                issues.append("To satisfy text and creator rotation, supply approved texts or identified speech from additional distinct "
                              "creators for these slots: " + ", ".join(f"{fmt} {n}" for fmt,n in missing.items()) + ".")
                break
    return report, issues, plan
