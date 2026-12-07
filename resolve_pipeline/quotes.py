"""Approved creator texts harvested into the local genre bank."""
from pathlib import Path
import json
import re
from .poetry import reading_seconds


def genre_catalog():
    """Read local exports afresh so a running dashboard sees new candidates."""
    import os
    # Anchor to the checkout, where tools/harvest_text.py writes, not the launch folder.
    folder = Path(__file__).resolve().parents[1] / "state" / "genre_quotes"
    paths = [folder / "genre_quotes.jsonl",
             Path(os.environ.get("RESOLVE_GENRE_BANK", folder / "candidates.jsonl"))]
    rows = {}
    seen = set()
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            creator = (row.get("creator") or row["speaker"]).strip().lstrip("@").casefold()
            key = " ".join(row["text"].casefold().split())
            if key in seen:
                continue
            seen.add(key)
            rows[row["id"]] = {**row, "creator": creator, "speaker": creator}
    return rows


APPROVED = {"active", "pinned", "long"}


def production_bank(rows, states):
    from collections import Counter
    shares = Counter(q["creator"] for q in rows.values() if states.get(q["id"]) in APPROVED)
    total = sum(shares.values())
    issues = []
    if len(shares) < 15:
        issues.append(f"Approved creators {len(shares)}/15, need {15-len(shares)} more.")
    issues.extend(f"@{name}: {count}/{total} exceeds 20%." for name,count in sorted(shares.items()) if 5*count > total)
    return shares, issues


def is_paragraph(text):
    return len(text.split()) >= 26 or bool(re.search(r"[.!?]\s+\S", text.strip()))


def genre_choices(format_id, excluded, speakers, states, rows):
    choices = []
    for q in rows.values():
        if (states.get(q["id"]) not in APPROVED or format_id not in q["formats"]
                or q["id"] in excluded or q["creator"] in speakers):
            continue
        body = q["text"]
        if reading_seconds(body, format_id) > 35 and states[q["id"]] != "long":
            continue
        if format_id == "P" and not is_paragraph(body):
            continue
        cut = q.get("split") if format_id == "F4" else None
        if format_id == "F4" and not (isinstance(cut, int) and 0 < cut < len(body)
                                      and (body[cut].isspace() or body[cut-1].isspace())):
            continue
        choices.append({**q, "long_approved": states[q["id"]] == "long", "hook": body[:cut].rstrip(), "lines": [body[cut:].lstrip()] if cut else []})
    return sorted(choices, key=lambda q: (reading_seconds(q["text"],format_id) <= 25, states[q["id"]] == "pinned", q.get("views") or 0, q["id"]), reverse=True)


def select_genre(format_id, excluded, speakers, states):
    choices = genre_choices(format_id, excluded, speakers, states, genre_catalog())
    if not choices:
        raise ValueError(f"No approved {format_id} creator text meets the format and rotation rules.")
    return choices[0]
