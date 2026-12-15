"""Sentence-bounded speech selection and music matching for F1."""
from dataclasses import dataclass, replace
from pathlib import Path
import re
import subprocess

from .jit_guard import librosa_lock
from .reel_text import gemini_json

QUIET_MOODS = {"calm resolve", "grief-to-strength", "melancholic", "reflective"}
MOODS = QUIET_MOODS | {"aggressive", "defiant"}
TERMINAL = re.compile(r"""[.!?]['"’”)]*$""")


@dataclass(frozen=True)
class Passage:
    words: tuple
    energy: float
    clip_start_ms: int
    clip_end_ms: int

    @property
    def transcript(self):
        return " ".join(word.text for word in self.words)


def candidates(words, energy=lambda a, b: 0):
    """Enumerate complete passages. Unpunctuated tails do not qualify."""
    bounds = [0]
    for index, word in enumerate(words):
        if TERMINAL.search(word.text) and not re.fullmatch(r"(?:[A-Z]|Mr|Mrs|Dr|Ms|St)\.", word.text):
            bounds.append(index + 1)
    for i, begin in enumerate(bounds[:-1]):
        start = words[begin].start_ms
        for finish in bounds[i + 1:]:
            end = words[finish - 1].end_ms
            if end - start > 35000:
                break
            if end - start >= 20000:
                yield Passage(tuple(words[begin:finish]), energy(start, end), start, end)


def select_passage(words, samples, key="", sample_rate=16000):
    import numpy as np

    squares = np.concatenate(([0], np.cumsum(np.square(samples, dtype=np.float64))))

    def energy(start, end):
        lo = min(start * sample_rate // 1000, len(squares) - 1)
        hi = min(end * sample_rate // 1000, len(squares) - 1)
        return float(np.sqrt(max(0, squares[hi] - squares[lo]) / (hi - lo))) if hi > lo else 0

    options = sorted(candidates(words, energy), key=lambda p: (p.energy, len(p.words)), reverse=True)
    if not options:
        raise ValueError("Speech has no complete sentence-bounded passage lasting 20–35 seconds.")
    standard = [p for p in options if p.clip_end_ms-p.clip_start_ms <= 25000]
    shortlist = (standard or options)[:16]
    model = None
    selected, reason = shortlist[0], "Highest speech RMS among complete 20–35s passages."
    if key:
        supplied = "\n".join(f"{i}: {p.transcript}" for i, p in enumerate(shortlist))
        data = gemini_json(key, "Pick a self-contained gym motivational excerpt from these numbered sentence-bounded passages. "
                           "Return JSON with integer index, mood (aggressive, defiant, calm resolve, reflective, melancholic, grief-to-strength), "
                           f"energy (number 0–1), and short reason.\n{supplied}")
        if isinstance(data, dict) and type(data.get("index")) is int and 0 <= data["index"] < len(shortlist):
            selected, reason = shortlist[data["index"]], str(data.get("reason", "Gemini selected passage."))[:300]
            if isinstance(data.get("mood"), str) and data["mood"] in MOODS:
                model = dict(data, energy=data.get("energy", .36 if data["mood"] in QUIET_MOODS else .75))
    tags = resolve_mood(selected.transcript, model)
    tags["extended"] = selected.clip_end_ms-selected.clip_start_ms > 25000
    if not valid_tags(model):
        tags["passage_reason"] = reason + " " + tags["passage_reason"]
    return selected, tags


def decode_speech(path, limit=None, *, start=0):
    import numpy as np

    duration = ["-t", str(limit)] if limit else []
    pcm = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                                   "-ss", str(start), "-i", str(Path(path).resolve()), *duration, "-map", "0:a:0", "-ac", "1",
                                   "-ar", "16000", "-f", "f32le", "pipe:1"], timeout=180)
    return np.frombuffer(pcm, dtype="<f4")


def relative_words(passage):
    return [replace(word, start_ms=word.start_ms - passage.clip_start_ms,
                    end_ms=word.end_ms - passage.clip_start_ms) for word in passage.words]


QUIET_MAX = .60
INTENSE_MIN = .55
TAG_VERSION = 2
VIRAL_METHODS = {"youtube_replay", "social", "gemini"}
# Not viral evidence: a structural cut for songs without replay data (see music_cut).
STRUCTURAL_METHOD = "structural_section"
CUT_METHODS = VIRAL_METHODS | {STRUCTURAL_METHOD}


def eligible_method(meta):
    return meta.get("timestamp_method") in CUT_METHODS


def valid_tags(tags):
    return (isinstance(tags, dict) and isinstance(tags.get("mood"), str)
            and tags["mood"] in MOODS and type(tags.get("energy")) in (float, int)
            and 0 <= tags["energy"] <= 1)


def song_family(tags):
    if valid_tags(tags):
        if tags["mood"] in QUIET_MOODS:
            if tags["energy"] <= QUIET_MAX:
                return "quiet"
        elif tags["energy"] >= INTENSE_MIN:
            return "intense"
    return None


def song_start(meta):
    # Even the shortest standard reel must contain the replay marker.
    return max(0, min(meta["timestamp"], meta["duration"] - 20))


def song_tags(path, title, *, start=0):
    """Measure the section we actually mix. A source hint cannot override loud audio."""
    import numpy as np

    pcm = decode_speech(path, limit=25, start=start)
    if not pcm.size:
        raise ValueError("Song has no audio samples.")
    with librosa_lock():  # see jit_guard: concurrent JIT cache writes segfault
        import librosa
        tempo, _ = librosa.beat.beat_track(y=pcm, sr=16000)
    bpm = float(np.atleast_1d(tempo)[0])
    rms = float(np.sqrt(np.mean(pcm ** 2)))
    if not np.isfinite([bpm, rms]).all() or rms < .001:
        raise ValueError("Unmeasurable or silent song cut.")
    energy = round(.5 * min(bpm / 180, 1) + .5 * min(rms * 5, 1), 3)
    hard = re.search(r"phonk|gym[ _-]?edit|montagem|brazilian funk|aggressive|hardstyle", title, re.I)
    soft = re.search(r"ambient|lo.?fi|melanchol|sad|academia|piano|slowed|reverb", title, re.I)
    if hard and not re.search(r"sad phonk", title, re.I):
        mood = "defiant"
    elif soft:
        mood = "melancholic" if re.search("melanchol|sad", title, re.I) else "reflective"
    else:
        mood = "aggressive" if energy > QUIET_MAX else "calm resolve"
    source = "title/playlist and cut tempo + RMS" if hard or soft else "cut tempo + RMS only"
    return {"bpm": round(bpm, 1), "energy": energy, "mood": mood, "mood_source": source,
            "start": start, "version": TAG_VERSION}


def music_distance(speech, music):
    same_family = (speech["mood"] in QUIET_MOODS) == (music["mood"] in QUIET_MOODS)
    penalty = 0 if speech["mood"] == music["mood"] else .2 if same_family else .65
    return abs(speech["energy"] - music["energy"]) + penalty


def match_distance(text, song):
    """None means ineligible, including for a pinned or reserved recording."""
    if not valid_tags(text):
        return None
    family = "quiet" if text["mood"] in QUIET_MOODS else "intense"
    if song_family(song) != family:
        return None
    distance = music_distance(text, song)
    if distance <= (.25 if text.get("extended") else .40) + 1e-9:
        return distance
    return None


SAD = re.compile(r"\b(grief|grieving|mourn\w*|lonel\w*|goodbye|heartbreak|miss (?:you|him|her|them)|tears|sadness)\b", re.I)
SOFT = re.compile(r"\b(quiet\w*|silence|stillness|memories|remember|reflect\w*|forgiv\w*|let go|healing|peace|gentle)\b", re.I)
STRONG = re.compile(r"\b(defian\w*|defy|fight back|prove them wrong|refuse(?:d)? to (?:quit|lose|surrender|give up|back down)|unstoppable|won.t back down)\b", re.I)


def resolve_mood(text, model=None, stored=None):
    # A refusal to say goodbye is not a call to arms.
    if SAD.search(text):
        return dict(mood="melancholic", energy=.32, passage_reason="Loss or longing in the words.")
    if SOFT.search(text) and not STRONG.search(text):
        return dict(mood="reflective", energy=.38, passage_reason="Quiet or reflective language.")
    if valid_tags(model):
        if model["mood"] not in QUIET_MOODS and valid_tags(stored) and stored["mood"] in QUIET_MOODS and not STRONG.search(text):
            return dict(mood=stored["mood"], energy=stored["energy"], passage_reason="Kept quiet harvest tag on conflicting model evidence.")
        reason = " ".join(str(model.get("reason", "")).split())[:250]
        return dict(mood=model["mood"], energy=model["energy"], passage_reason="Gemini on supplied words. " + reason)
    if STRONG.search(text):
        return dict(mood="defiant", energy=.75, passage_reason="Explicit resistance in the words.")
    if valid_tags(stored):
        return dict(mood=stored["mood"], energy=stored["energy"], passage_reason="Stored creator-text classification.")
    return dict(mood="calm resolve", energy=.35, passage_reason="Local fallback without a strong intensity cue.")


def text_mood(text, key, stored=None):
    data = gemini_json(key, "Classify the emotional delivery of this supplied text only. Do not rewrite it. "
                       "Quiet loss, resilience and reflection are not aggression. Return JSON with mood "
                       "(calm resolve, reflective, melancholic, grief-to-strength, aggressive or defiant), "
                       "energy from 0 to 1, and brief reason. Text follows.\n" + text) if key else None
    return resolve_mood(text, data, stored)


def footage_distance(mood, tags):
    if not tags:
        return 2.0
    distance = abs(mood["energy"] - tags["intensity"])
    scores = tags.get("scores")
    if not scores:
        return distance
    preferred = (("an intense sprint", "bright daytime training")
                 if mood["mood"] in {"aggressive", "defiant"} else
                 ("dark moody gym at night", "a lone runner at dusk", "slow-motion lifting"))
    affinity = sum(scores.get(label, 0) for label in preferred)
    return distance + .4 * (1 - min(1., affinity))
