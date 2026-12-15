"""Build a bounded acquisition candidate list from public feeds and YouTube metadata."""
from collections import defaultdict
from itertools import zip_longest
import json
from pathlib import Path
import re
import subprocess
import sys

from resolve_pipeline.acquisition_keys import asset_keys, watch_url, words
from resolve_pipeline.public_sources import article_watch_links, spotify_playlist_tracks
from tools.m0_probe import blocked_text


ROOT = Path(__file__).resolve().parents[1]


def youtube(target):
    command = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--skip-download", "--dump-single-json",
               "--no-warnings", "--socket-timeout", "15", "--retries", "1", "--", target]
    process = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=75)
    if blocked_text(process.stderr):
        raise ValueError("provider_challenge")
    if process.returncode:
        print("YouTube metadata request failed; skipping candidate.")
        return []
    payload = json.loads(process.stdout)
    rows = payload.get("entries") if payload.get("_type") == "playlist" else [payload]
    return [row for row in rows or [] if isinstance(row, dict)]


def video_item(row, kind, page):
    identifier, duration = row.get("id"), row.get("duration")
    ceiling = 300 if kind == "song" else 900
    if (not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", identifier)
            or type(duration) not in (int, float) or not 22 <= duration <= ceiling
            or row.get("live_status") in {"is_live", "is_upcoming"}):
        return None
    return {"kind": kind, "source": f"https://www.youtube.com/watch?v={identifier}",
            "title": row.get("title") or identifier, "duration": duration,
            "source_pages": [page], "views": row.get("view_count") or 0,
            "upload_date": row.get("upload_date") or ""}


def rank(entries, existing):
    seen = set(existing)
    ordered = sorted(entries, key=lambda item: (
        bool(item.get("pinned")), len(set(item.get("source_pages", []))),
        item.get("upload_date", ""), item.get("views", 0)), reverse=True)
    for item in ordered:
        keys = asset_keys(item)
        if not keys.intersection(seen):
            seen.update(keys)
            yield item


def balanced_entries(entries):
    """Keep ranking within each feed without letting a popular feed take every attempt.
    The hand-picked seed list only fills in after the live feeds."""
    pools = defaultdict(list)
    pins, seeds = [], []
    for item in entries:
        if item.get("pinned"):
            pins.append(item)
        elif item.get("discovered_via") == "seed_list":
            seeds.append(item)
        else:
            pools[item.get("genre") or item["kind"]].append(item)
    yield from pins
    for group in zip_longest(*pools.values()):
        yield from (item for item in group if item)
    yield from seeds


def published_tracks(config, existing, lookup, events):
    """Independent of Spotify embeds. Require a matching artist, exact recording and Topic metadata."""
    for title, artist, genre in config.get("published_tracks", []):
        seed = {"kind": "song", "title": f"{title} — {artist}", "genre": genre, "discovered_via": "seed_list"}
        if asset_keys(seed) & existing:
            continue
        query = f"ytsearch4:{title} {artist} official audio"
        event = {"source": query, "genre": genre, "result": "no_matching_release"}
        events.append(event)
        for row in lookup(query):
            item = video_item(row, "song", query)
            if not item or not (row.get("channel") or "").endswith(" - Topic"):
                continue
            if words(row.get("track") or item["title"]) != words(title):
                continue
            if words(artist) not in words(row.get("artist") or row["channel"]):
                continue
            event.update(result="matched", watch=item["source"])
            yield {**item, **seed, "duration_reference": "youtube_metadata"}
            break


def discover(config, pins, existing, fetch, search=youtube, *, track_limit=45, events=None):
    events = [] if events is None else events

    def lookup(target):
        try:
            return search(target)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            if str(error) == "provider_challenge":
                raise
            events.append({"source": target, "error": type(error).__name__})
            return []

    candidates = [{**item, "pinned": True, "discovered_via": "pin"} for item in pins]
    tracks = {}
    for page in config["spotify_playlists"]:
        try:
            playlist = spotify_playlist_tracks(fetch(page))
            events.append({"source": page, "genre": config.get("playlist_genres", {}).get(page, "phonk"),
                           "parsed_tracks": len(playlist)})
        except (ValueError, OSError) as error:
            events.append({"source": page, "error": str(error)})
            print(f"Spotify source skipped ({type(error).__name__}).")
            continue
        for track in playlist:
            record, pages = tracks.setdefault(track.id, (track, set()))
            pages.add(page)
    unsynced_tracks = []
    for track, pages in tracks.values():
        seed = {"kind": "song", "spotify_id": track.id, "title": f"{track.title} — {track.artist}"}
        if not asset_keys(seed) & existing:
            unsynced_tracks.append((track, pages, seed))
    by_genre = defaultdict(list)
    for track, pages, seed in sorted(unsynced_tracks, key=lambda row: -len(row[1])):
        genre = next((config.get("playlist_genres", {})[p] for p in sorted(pages)
                      if p in config.get("playlist_genres", {})), "phonk")
        by_genre[genre].append((track, pages, seed, genre))
    # Interleave feeds before the lookup budget is exhausted by the first playlist.
    balanced = [entry for group in zip_longest(*by_genre.values()) for entry in group if entry]
    for track, pages, seed, genre in balanced[:track_limit]:
        event = {"source": sorted(pages), "genre": genre, "title": seed["title"], "result": "no_results"}
        events.append(event)
        for row in lookup(f"ytsearch4:{track.title} {track.artist} official audio"):
            event["result"] = "invalid_video"
            item = video_item(row, "song", sorted(pages)[0])
            if item is None:
                continue
            title = words(item["title"])
            artist = words(track.artist.split(",")[0])
            if abs(item["duration"] - track.duration_seconds) > 3:
                event["result"] = "duration_mismatch"
                continue
            event["result"] = "title_or_artist_mismatch"
            if (words(track.title) in title
                    and (artist in title or artist in words(row.get("channel") or row.get("uploader") or ""))):
                event.update(result="matched", watch=item["source"])
                candidates.append({**item, **seed, "duration": track.duration_seconds,
                                   "genre": genre, "source_pages": sorted(pages),
                                   "duration_reference": "spotify", "discovered_via": "playlist"})
                break
    # After the playlists, so a track found in both keeps its playlist evidence.
    candidates.extend(published_tracks(config, existing, lookup, events))

    for kind, pages in (("song", config["song_articles"]), ("clip", config["training_pages"])):
        links = {}
        for page in pages:
            try:
                for url in article_watch_links(fetch(page)):
                    links.setdefault(url, []).append(page)
            except (OSError, ValueError) as error:
                events.append({"source": page, "error": str(error)})
                print(f"Article source skipped ({type(error).__name__}).")
        for url, appearances in list(links.items())[:30]:
            if asset_keys({"kind": kind, "source": url}) & existing:
                continue
            for row in lookup(url):
                item = video_item(row, kind, appearances[0])
                if not item:
                    continue
                if kind == "song":
                    title = words(item["title"])
                    if not any(tag in title for tag in ("phonk", "gym edit", "montagem", "funk")):
                        continue
                    item.update(genre="gym_edit", duration_reference="youtube_metadata", discovered_via="article")
                    if row.get("track") and row.get("artist"):
                        item["title"] = f"{row['track']} — {row['artist']}"
                item["source_pages"] = appearances
                candidates.append(item)
    for query in config["training_searches"]:
        for row in lookup(f"ytsearch15:{query}"):
            item = video_item(row, "clip", f"youtube-search:{query}")
            if item:
                candidates.append(item)
    for query in config.get("cinematic_searches", []):
        for row in lookup(f"ytsearch15:{query}"):
            item = video_item(row, "clip", f"youtube-search:{query}")
            if item:
                candidates.append({**item, "content": "dark_cinematic"})
    merged = {}
    for item in candidates:
        item["source"] = watch_url(item["source"]) or item["source"]
        key = (item["kind"], item["source"])
        previous = merged.setdefault(key, item)
        if previous is not item:
            previous["source_pages"] = sorted(set(previous.get("source_pages", []) + item.get("source_pages", [])))
            for field in ("spotify_id", "genre", "duration_reference"):
                if field in item:
                    previous.setdefault(field, item[field])
    return list(balanced_entries(rank(merged.values(), existing)))
