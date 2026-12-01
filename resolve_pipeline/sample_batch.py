"""Plan the complete office Review batch before inserting its first reel."""
from collections import Counter
from pathlib import Path
from contextlib import closing
import json
import sqlite3

from . import quotes

OFFICE_FORMATS = ("P", "L", "F4") * 2


def inspect_batch(pipeline, formats=OFFICE_FORMATS, *, imported=True):
    rows = quotes.genre_catalog()
    states = pipeline.quote_states()
    active = [q for q in rows.values() if states.get(q["id"]) in {"active", "pinned"}]
    shares = Counter(q["creator"] for q in active)
    pending = sum(states.get(q["id"], "candidate") == "candidate" for q in rows.values())
    report = [f"Pending candidates: {pending}. Approved texts: {len(active)} from {len(shares)} distinct creators.",
              "Approved creator shares: " + (", ".join(
                  f"@{k} {v}/{len(active)} ({100*v/len(active):.1f}%)" for k,v in sorted(shares.items())) or "none")]
    issues = []
    if any(fmt in {"P","L","F4"} for fmt in formats):
        if len(shares) < 15:
            issues.append(f"Approved creators {len(shares)}/15, need {15-len(shares)} more.")
        for creator, count in shares.items():
            if 5*count > len(active):
                issues.append(f"@{creator} above 20%: approve {5*count-len(active)} other-creator texts or retire excess.")
    with closing(sqlite3.connect(pipeline.database)) as db:
        history = [json.loads(raw or "{}") for raw, in db.execute(
            "SELECT video_text FROM reels WHERE status NOT IN ('queued','skipped','failed') ORDER BY id DESC LIMIT 200")]
        for kind, col, window in (("clip","clip_id",10), ("song","song_id",5)):
            assets = {i for i,path in db.execute("""
                SELECT l.id,l.path FROM library l LEFT JOIN imported_media m ON m.path=l.path AND m.kind=l.kind
                WHERE l.kind=? AND l.retired=0 AND (?=0 OR m.path IS NOT NULL)""",(kind,int(imported)))
                if Path(path).is_file()}
            recent = [i for i, in db.execute(f"SELECT {col} FROM measured_reels ORDER BY reel_id DESC LIMIT ?", (window,))]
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
            continue
        pool = quotes.genre_choices(fmt, excluded, (), states, rows)
        pools[fmt] = pool
        creators = len({q["creator"] for q in pool})
        label = "natural reveals" if fmt == "F4" else "texts"
        pending_format = sum(fmt in q["formats"] and states.get(q["id"], "candidate") == "candidate" for q in rows.values())
        report.append(f"{fmt}: {pending_format} pending, {len(pool)} eligible approved {label}, need {max(0,required-len(pool))} more; "
                      f"{creators} distinct creators, need {max(0,required-creators)} more for this pair.")
        if len(pool) < required or creators < required:
            issues.append(report[-1])

    pool_ids = {fmt: {q["id"] for q in pool} for fmt, pool in pools.items()}

    def assign(index, used, recent, allowance):
        if index == len(formats):
            return []
        fmt = formats[index]
        tried = set()
        for q in pools.get(fmt, [None]):
            if q and (q["id"] in used or q["creator"] in recent):
                continue
            if q:
                signature = q["creator"], frozenset(f for f in formats[index+1:] if q["id"] in pool_ids.get(f, ()))
                if signature in tried:
                    continue
                tried.add(signature)
            result = assign(index+1, used | ({q["id"]} if q else set()),
                            ([q["creator"] if q else None] + recent)[:4], allowance)
            if result is not None:
                return [q] + result
        if allowance and fmt != "F1":
            result = assign(index+1, used, ([None] + recent)[:4], allowance-1)
            if result is not None:
                return [None] + result
        return None

    recent = [row.get("creator") for row in history[:4]]
    plan = assign(0, set(), recent, 0)
    if plan is None:
        for more in range(1, len(formats)+1):
            example = assign(0, set(), recent, more)
            if example is not None:
                missing = Counter(fmt for fmt, q in zip(formats, example) if q is None and fmt != "F1")
                issues.append("To satisfy text and creator rotation, approve unused texts from additional distinct "
                              "creators for these slots: " + ", ".join(f"{fmt} {n}" for fmt,n in missing.items()) + ".")
                break
    return report, issues, plan
