"""Editorial contracts shared by generation, editing and rendering."""
import re

BAD = re.compile(r"\b(grind|beast mode|no excuses|hustle|reps?|gains|leg day)\b|^(earn|push|rise|chase|never quit|keep going)\b", re.I)
SENTENCES = re.compile(r"(?<=[.!?])\s+")


def reading_seconds(text, fmt):
    # 198 words/minute plus four seconds to orient and finish reading.
    return max(20.0, len(text.split()) / 3.3 + 4.0)



def validate_piece(text, fmt):
    if not isinstance(text, str):
        raise ValueError("Enter a piece of text.")
    text = " ".join(text.split())
    low, high = (40, 75) if fmt == "P" else (10, 25)
    if not low <= len(text.split()) <= high or not re.fullmatch(r"[A-Za-z0-9’' ,.!?—–:;-]+", text):
        raise ValueError(f"Use {low}–{high} words of sentence-case English prose.")
    if not text[0].isupper() or re.search(r"\b[A-Z]{3,}\b", text) or text.isupper() or BAD.search(text) or text[-1] not in ".!?":
        raise ValueError("Use a complete, quiet observation without slogans.")
    if fmt == "L" and len(SENTENCES.split(text)) != 1:
        raise ValueError("A one-liner needs one sentence.")
    if fmt == "P" and not 3 <= len(SENTENCES.split(text)) <= 4:
        raise ValueError("A paragraph needs three or four sentences.")
    return text


def as_fields(text, fmt):
    if fmt == "F4":
        parts = re.split(r",\s+|\s+(?=until\b|before\b|but\b|though\b|when\b)", text, maxsplit=1)
        if len(parts) != 2 or min(len(p.split()) for p in parts) < 3:
            raise ValueError("A reveal needs two distinct clauses.")
        return {"hook": parts[0], "lines": [parts[1]]}
    return {"hook": text, "lines": []}
