"""Render P, L, F1 and F4 from local media into the dashboard Review queue."""
import argparse
import json
import os
from pathlib import Path

from resolve_pipeline.config import read_env_file
from resolve_pipeline.control import Pipeline
from resolve_pipeline.reels import configured_builder
from resolve_pipeline.sample_batch import PROOF_SLOTS, inspect_batch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("state", "video", "song"):
        parser.add_argument(f"--{name}", type=Path, required=name == "state")
    parser.add_argument("--music-proof", action="store_true",
                        help="Five approved, standard-length Review samples with verified imported media.")
    parser.add_argument("--speech", type=Path)
    parser.add_argument("--formats", nargs="+", choices=("P","L","F1","F4"), default=["P","L","F1","F4"])
    parser.add_argument("--whisper-model", type=Path)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    if args.music_proof and (args.video or args.song or args.speech):
        parser.error("Music proof uses the imported dashboard library only.")
    if args.music_proof and not (args.state / "reels.sqlite3").is_file():
        parser.error("Music proof needs an existing dashboard.")
    builder = configured_builder(read_env_file(args.env_file) | dict(os.environ), whisper_model=args.whisper_model)
    if bool(args.video) != bool(args.song):
        parser.error("Supply both --video and --song or use the imported library.")
    pipeline = Pipeline(args.state, [args.video] if args.video else [], reel_builder=builder)
    if args.song:
        pipeline.add_song(args.song)
    if args.speech:
        pipeline.add_speech(args.speech)
    formats = PROOF_SLOTS if args.music_proof else args.formats * 2
    report, issues, plan = inspect_batch(pipeline, formats, imported=not args.video)
    print("\n".join(report), flush=True)
    if issues:
        parser.exit(1, "\n".join(issues) + "\n")
    samples = {}
    for format_id, text in zip(formats, plan):
        if args.music_proof:
            format_id = text["proof_format"]
        reel_id, = pipeline.enqueue(1, format_id, production_only=not args.video)
        pipeline._render(reel_id, planned_text=text)
        _, state, error = next(row for row in pipeline.list_reels() if row[0] == reel_id)
        samples[reel_id] = {"id": reel_id, "state": state, "error": error}
        if args.music_proof:
            samples[reel_id].update(format=format_id, text_id=text["id"], creator=text["creator"],
                                    text=text["text"], decision=pipeline.music_decisions().get(reel_id),
                                    file=str(pipeline.directory/f"{reel_id}.mp4"))
            (pipeline.directory/f"music-proof-{min(samples)}.json").write_text(
                json.dumps(list(samples.values()), indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({format_id: samples[reel_id]}), flush=True)
    return 0 if all(row["state"] == "review" for row in samples.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
