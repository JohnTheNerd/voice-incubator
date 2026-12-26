"""Stage Voice PE assets in a separate Incubator data folder."""

import argparse
import json
import re
import shutil
from pathlib import Path

from voice_incubator.mixednet import load

# The ESPHome package overrides two of the manifest cutoffs.
MODELS = {"hey_morgan": 0.97, "hey_morgan_take_2": 0.97, "hey_morgan_take_3": 0.95}
RIVALS = ["hey martin", "hey marvin", "hey megan", "good morning"]


def stage_model(model, words, name, phrase=None, cutoff=None):
    if not re.fullmatch("[a-z0-9_]+", name) or name in {"stop", "vad"}:
        raise ValueError("Use a distinct lowercase model id")
    manifest = json.loads(model.with_suffix(".json").read_text())
    # Only publish the fields required by the wake-word loader.
    manifest = {key: manifest[key] for key in (
        "type", "wake_word", "trained_languages", "version", "micro"
    ) if key in manifest}
    if phrase:
        # The display label may include 'Take 3'. The spoken phrase never does.
        manifest.setdefault("trained", {})["phrase"] = phrase
    if cutoff is not None:
        manifest["micro"]["probability_cutoff"] = cutoff
    target = words / f"{name}.tflite"
    manifest["model"] = target.name
    meta = target.with_suffix(".json")
    if target.exists() and target.read_bytes() != model.read_bytes():
        raise ValueError(f"Refusing to replace {target}")
    if meta.exists() and json.loads(meta.read_text()) != manifest:
        raise ValueError(f"Refusing to replace {meta}")
    compiled = load(model)
    print(
        name,
        len(compiled.blob),
        "bytes, cutoff",
        manifest["micro"]["probability_cutoff"],
        "window",
        compiled.sliding_window_size,
    )
    if not target.exists():
        shutil.copyfile(model, target)
    if not meta.exists():
        meta.write_text(json.dumps(manifest, indent=2) + "\n")


def stage(source: Path, data: Path):
    words = data / "wake_words"
    words.mkdir(parents=True, exist_ok=True)
    for name, cutoff in MODELS.items():
        stage_model(source / f"{name}.tflite", words, name, "hey morgan", cutoff)
    timer = data / "timer-finished.flac"
    if not timer.exists():
        shutil.copyfile(source / timer.name, timer)


def initialize(data):
    defaults = {
        "stt_always": True,
        "wake_words": ["hey_morgan_take_3"],
        "keep_audio": False,
    }
    tuning = {name: {"confusables": RIVALS} for name in MODELS}
    for filename, contents in [("settings.json", defaults), ("wake_words.json", tuning)]:
        path = data / filename
        if not path.exists():
            with path.open("x") as out:
                json.dump(contents, out, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--init", action="store_true", help="seed new donor settings and verifier")
    parser.add_argument("--extra", nargs=2, action="append", metavar=("MODEL.tflite", "ID"))
    args = parser.parse_args()
    stage(args.source, args.data)
    for path, name in args.extra or []:
        stage_model(Path(path), args.data / "wake_words", name)
    if args.init:
        initialize(args.data)
