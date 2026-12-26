"""Fetch only the publicly released Hey Morgan models and timer sound."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from .prepare import MODELS, initialize, stage

REV = "5bc9ce2686f388ae7faba9cc86b90cc617f5ed9b"
SOURCE = f"https://raw.githubusercontent.com/JohnTheNerd/home-assistant-voice-pe-configs/{REV}"


def assemble(source: Path, destination: Path):
    stage(source, destination)
    initialize(destination)


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        names = [name + ext for name in MODELS for ext in (".json", ".tflite")]
        for name in [*names, "timer-finished.flac"]:
            with urlopen(SOURCE + "/" + name, timeout=30) as response:
                (folder / name).write_bytes(response.read())
        assemble(folder, Path("defaults"))
