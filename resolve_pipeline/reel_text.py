"""Validate creator-bank text burned into a reel, plus the shared Gemini JSON helper."""
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import poetry

MODEL = "gemini-2.5-flash"


def normalized(line):
    return " ".join(re.findall(r"[a-z0-9]+", line.casefold()))


def checked_text(hook, lines, format_id):
    if format_id in {"P", "L", "F4"}:
        if not isinstance(lines, list) or len(lines) != (1 if format_id == "F4" else 0):
            raise ValueError("Unexpected number of text blocks.")
        poetry.validate_piece(" ".join([hook, *lines]), format_id)
        return {"hook": hook, "lines": lines}
    raise ValueError(f"{format_id} carries no on-screen text. F1 shows speech captions only.")


def gemini_json(api_key, prompt):
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                         "generationConfig": {"responseMimeType": "application/json",
                                              "temperature": 0.85}}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    try:
        with urlopen(request, timeout=12) as response:
            payload = json.load(response)
        return json.loads(payload["candidates"][0]["content"]["parts"][0]["text"])
    except HTTPError as error:
        error.close()
        return None
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None
