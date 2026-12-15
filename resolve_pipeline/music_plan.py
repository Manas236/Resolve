"""How many quiet and intense songs the library needs, from the approved text mix.

A family's 7-day need: enough distinct eligible songs that the next 7 days of
posts in that family need no repeat, and never fewer than ROTATION_MIN, because
song rotation skips the last five songs. The library target splits the overall
song budget by the approved texts' mood mix and never drops below the need.
F1 speeches are not in the mix: their mood is only known once a passage is picked.
"""
from collections import Counter
from contextlib import closing
import json
import math
from pathlib import Path
import sqlite3

from .speech_edit import QUIET_MOODS, TAG_VERSION, song_family, song_start, valid_tags, eligible_method

POSTS_PER_DAY = 2
DAYS = 7
ROTATION_MIN = 6  # _match_song skips the last 5 songs used
LIBRARY_TOTAL = 20
FAMILIES = ("quiet", "intense")


def text_family(tags):
    if not valid_tags(tags):
        return None
    return "quiet" if tags["mood"] in QUIET_MOODS else "intense"


def approved_text_mix(pipeline):
    """Counts of approved creator texts per family, using the same classifier as rendering."""
    from . import quotes

    states = pipeline.quote_states()
    mix = Counter()
    for key, row in quotes.genre_catalog().items():
        if states.get(key) in quotes.APPROVED:
            mix[text_family(pipeline.classify_text(row)) or "unclassified"] += 1
    return mix


def shares(mix):
    classified = sum(mix.get(f, 0) for f in FAMILIES)
    if not classified:
        return {f: 1 / len(FAMILIES) for f in FAMILIES}
    return {f: mix.get(f, 0) / classified for f in FAMILIES}


def weekly_need(mix, *, posts_per_day=POSTS_PER_DAY, days=DAYS):
    need = {}
    for family, share in shares(mix).items():
        demand = math.ceil(posts_per_day * days * share)
        need[family] = 0 if demand == 0 else max(ROTATION_MIN, demand)
    return need


def targets(mix, total=LIBRARY_TOTAL):
    need = weekly_need(mix)
    return {f: max(need[f], round(total * share)) for f, share in shares(mix).items()}


def cached_song_families(database):
    """Eligible songs per family from tags already measured at the mixed cut.

    Review must not decode audio on a page load, so unmeasured songs are counted
    separately; they get measured the first time a render considers them.
    """
    counts = Counter()
    with closing(sqlite3.connect(database)) as db:
        rows = db.execute("""SELECT l.path, m.metadata, s.tags FROM library l
                             JOIN imported_media m USING(path) LEFT JOIN song_moods s USING(path)
                             WHERE l.kind='song' AND l.retired=0""").fetchall()
    for path, raw, cached in rows:
        meta = json.loads(raw or "{}")
        if not Path(path).is_file():
            counts["missing"] += 1
            continue
        if not eligible_method(meta):
            counts["no usable cut"] += 1
            continue
        tags = json.loads(cached) if cached else None
        if not tags or tags.get("version") != TAG_VERSION or tags.get("start") != song_start(meta):
            counts["not measured yet"] += 1
            continue
        counts[song_family(tags) or "conflicting tags"] += 1
    return counts


def shortfalls(mix, songs):
    need = weekly_need(mix)
    demand = {f: math.ceil(POSTS_PER_DAY * DAYS * s) for f, s in shares(mix).items()}
    warnings = []
    for family in FAMILIES:
        have = songs.get(family, 0)
        if have < need[family]:
            warnings.append(
                f"{family.title()} music is short: {have} eligible songs, {need[family]} needed for the next "
                f"{DAYS} days ({demand[family]} {family} reels at {POSTS_PER_DAY}/day with no repeats; "
                f"rotation alone needs {ROTATION_MIN}). {family.title()} texts will be held until more songs are imported.")
    return warnings


def summary(pipeline):
    mix = approved_text_mix(pipeline)
    songs = cached_song_families(pipeline.database)
    return {"mix": dict(mix), "shares": shares(mix), "need": weekly_need(mix),
            "targets": targets(mix), "songs": dict(songs), "warnings": shortfalls(mix, songs)}
