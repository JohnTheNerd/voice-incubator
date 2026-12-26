"""Build in a clean, disposable clone. Only the publish job can update GitHub."""

import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT = "main"
STACK = {
    "feat/conversation-prepare": None,
    "feat/wake-chime": None,
    "feat/call-audio": None,
    "feat/timer-sound": None,
    "house/morgan": None,
}
OUTPUTS = {"morgan", "ha"}
IMAGE_BASE = "29203d88e4be6e478915a0b1c1de64f8399db497"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def remote(branch):
    ref = f"refs/remotes/origin/{branch}"
    found = git("for-each-ref", "--format=%(refname) %(objectname)", ref)
    return dict(line.split() for line in found.splitlines()).get(ref, "")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def package_version(old):
    # The Python package tracks main. Native libraries and models come from the tested image.
    delta = git(
        "diff",
        "--name-only",
        IMAGE_BASE,
        "HEAD",
        "--",
        "requirements.txt",
        "setup.py",
        "microwakeword",
        "sentence_stream",
        "wyoming_wake_kaldi",
        "adapt_ctc",
        "wake.yaml",
        "sounds",
        "requirements-training.txt",
        "Dockerfile",
    )
    require(not delta, "Review base image dependencies before publishing:\n" + delta)
    return "0.3.12." + str(int(old.get("version", "0.3.12.8").split(".")[-1]) + 1)


def package(heads, version, out):
    import os
    import tempfile
    from urllib.request import urlopen

    from morgan.assets import MODELS, SOURCE, assemble

    previous = remote("ha")
    require(bool(previous) == bool(remote("morgan")), "Generated branches out of sync")
    if previous:
        require(
            git("show", "-s", "--format=%s", previous) == "Publish " + remote("morgan"),
            "Review manual changes on ha",
        )
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        store = tmp / "store"
        app = store / "morgan_incubator"
        app.mkdir(parents=True)
        (store / "repository.yaml").write_text(
            'name: Morgan Voice\nurl: "https://github.com/JohnTheNerd/voice-incubator"\n'
            "maintainer: JohnTheNerd\n"
        )
        for name in ["config.yaml", "Dockerfile", "DOCS.md"]:
            (app / name).write_text(Path("morgan", name).read_text().replace("@VERSION@", version))
        (app / "CHANGELOG.md").write_text(
            f"# {version}\n\n[Source](https://github.com/JohnTheNerd/voice-incubator/commit/{heads['morgan']})\n"
        )
        models = tmp / "models"
        models.mkdir()
        for name in [k + ext for k in MODELS for ext in (".json", ".tflite")] + [
            "timer-finished.flac"
        ]:
            with urlopen(SOURCE + "/" + name, timeout=30) as response:
                (models / name).write_bytes(response.read())
        assemble(models, app / "defaults")

        # Reference the exact tested Git trees. No second editable copy of either package.
        env = {
            "GIT_INDEX_FILE": str(tmp / "index"),
            "PATH": os.defpath,
            "HOME": str(tmp),
            "TMPDIR": str(tmp),
            "GIT_CONFIG_NOSYSTEM": "1",
        }

        def index(*args):
            return subprocess.check_output(
                [
                    "git",
                    "--git-dir=" + str(Path(".git").resolve()),
                    "--work-tree=" + str(store),
                    *args,
                ],
                cwd=store,
                env=env,
                text=True,
            ).strip()

        index("read-tree", "--empty")
        index("add", "-f", "repository.yaml", "morgan_incubator")
        for folder in ("voice_incubator", "morgan"):
            index("read-tree", "--prefix=morgan_incubator/" + folder + "/", "HEAD:" + folder)
        # Leave only the runtime modules beneath morgan/. Supervisor scans for app manifests.
        for name in ("config.yaml", "Dockerfile", "DOCS.md"):
            index("update-index", "--force-remove", "morgan_incubator/morgan/" + name)
        tree = index("write-tree")
        parents = ["-p", previous] if previous else []
        heads["ha"] = git("commit-tree", tree, *parents, "-m", "Publish " + heads["morgan"])
        require(
            git("rev-parse", heads["ha"] + ":morgan_incubator/voice_incubator")
            == git("rev-parse", "HEAD:voice_incubator"),
            "Wrong package tree",
        )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    base = git("rev-parse", f"refs/remotes/vendor/{DEFAULT}")
    previous = remote("morgan")
    old = {}
    if previous:
        old = json.loads(git("show", previous + ":.morgan-lock.json"))
        require(
            git("show", "-s", "--format=%s", previous) == "Morgan " + old["version"],
            "Unexpected edit to generated morgan branch",
        )
        git("merge-base", "--is-ancestor", old["base"], base)
    original = {name: remote(name) for name in STACK}
    require(all(original.values()), "Missing a managed feature branch")
    tooling = git("rev-parse", f"origin/{DEFAULT}:.morgan/channel.py")
    inputs = dict(base=base, heads=original, tooling=tooling)
    if all(old.get(k) == v for k, v in inputs.items()):
        print("Already current")
        return
    heads = {}
    for name, parent in STACK.items():
        target = heads[parent] if parent else base
        start = original[name]
        # For stacked changes, exclude the previous parent even when it was amended.
        fork = git("merge-base", start, original[parent] if parent else base)
        if parent and parent in old.get("heads", {}):
            prior = old["heads"][parent]
            if git("merge-base", prior, start) == prior and git("merge-base", prior, fork) == fork:
                fork = prior
        git("switch", "-q", "--detach", start)
        if fork != target:
            git("rebase", "--onto", target, fork)
        heads[name] = git("rev-parse", "HEAD")
        require(heads[name] != target, f"{name} already upstream or empty. Review and retire it.")
    git("switch", "-q", "--detach", base)
    for name, sha in heads.items():
        git("merge", "--no-ff", "-m", "Include " + name, sha)

    version = package_version(old)
    state = dict(base=base, heads=heads, tooling=tooling, version=version)
    Path(".morgan-lock.json").write_text(json.dumps(state, indent=2) + "\n")
    git("add", ".morgan-lock.json")
    git("commit", "-m", "Morgan " + version)
    heads["morgan"] = git("rev-parse", "HEAD")
    package(heads, version, out)
    plan = {}
    refs = []
    for name, sha in heads.items():
        before = remote(name)
        if sha != before:
            ref = "refs/heads/candidate/" + name
            git("update-ref", ref, sha)
            refs.append(ref)
            plan[name] = [before, sha]
    git("bundle", "create", str(out / "changes.bundle"), *refs)
    (out / "plan.json").write_text(json.dumps(plan, indent=2))
    print("Candidate", version, heads["morgan"])


def publish(out):
    plan = json.loads((out / "plan.json").read_text())
    require(set(plan) <= set(STACK) | OUTPUTS and OUTPUTS <= set(plan), "Unexpected branches")
    git(
        "fetch",
        "--no-tags",
        str(out / "changes.bundle"),
        "refs/heads/candidate/*:refs/candidates/*",
    )
    leases, refs = [], []
    for name, (before, sha) in plan.items():
        require(
            re.fullmatch("[0-9a-f]{40}", sha)
            and (not before or re.fullmatch("[0-9a-f]{40}", before)),
            "Invalid object ID",
        )
        require(git("rev-parse", "refs/candidates/" + name) == sha, "Bundle differs from plan")
        if name == "ha" and before:
            git("merge-base", "--is-ancestor", before, sha)
        ref = "refs/heads/" + name
        leases.append(f"--force-with-lease={ref}:{before}")
        refs.append(sha + ":" + ref)
    git("push", "--atomic", *leases, "origin", *refs)


if __name__ == "__main__":
    {"build": build, "publish": publish}[sys.argv[1]](Path(sys.argv[2]).resolve())
