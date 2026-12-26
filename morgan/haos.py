"""Seed first-install assets and leave options and discovery to the upstream CLI."""

import os
import runpy
import shutil
import sys
from pathlib import Path


def seed(defaults, data, config):
    marker = data / ".morgan-initialized"
    if marker.exists():
        return
    for source in defaults.rglob("*"):
        if not source.is_file():
            continue
        relative = source.relative_to(defaults)
        target = (config if relative.parts[0] == "wake_words" else data) / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(source, target)
    marker.touch()


if __name__ == "__main__":
    if not os.environ.get("SUPERVISOR_TOKEN"):
        sys.exit("Start this app through Home Assistant Supervisor.")
    seed(Path("/usr/share/morgan-defaults"), Path("/data"), Path("/config"))
    runpy.run_module("morgan", run_name="__main__")
