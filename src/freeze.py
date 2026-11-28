"""Verify the committed scientific snapshot before allocating a study run."""

import hashlib
import importlib.metadata
import json
import platform
import subprocess
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(root, commit, path):
    return subprocess.run(
        ["git", "show", f"{commit}:{path}"], cwd=root, capture_output=True, check=True
    ).stdout


def record(root, dafny):
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()
    paths = (root / "FREEZE_INPUTS.txt").read_text().splitlines()
    assert paths and len(paths) == len(set(paths))
    files = []
    for name in paths:
        path = root / name
        assert (
            not path.is_symlink()
            and path.is_file()
            and not Path(name).is_absolute()
            and ".." not in Path(name).parts
        )
        value = path.read_bytes()
        assert sha(value) == sha(
            git_blob(root, commit, name)
        ), f"Uncommitted input: {name}"
        files.append({"path": name, "bytes": len(value), "sha256": sha(value)})
    manifest = {
        "frozen_commit": commit,
        "files": files,
        "dafny_executable_sha256": sha(dafny.read_bytes()),
        "python": platform.python_version(),
        "package_versions": {
            name: importlib.metadata.version(name) for name in ("cvc5", "numpy")
        },
    }
    with (root / "freeze.json").open("x") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    return manifest


def verify(root, dafny):
    manifest = json.loads((root / "freeze.json").read_text())
    names = [row["path"] for row in manifest["files"]]
    assert names == (root / "FREEZE_INPUTS.txt").read_text().splitlines() and len(
        names
    ) == len(set(names))
    assert (
        "src/freeze.py" in names
        and "src/study.py" in names
        and "src/validate_results.py" in names
    )
    for row in manifest["files"]:
        name = row["path"]
        path = root / name
        assert (
            not Path(name).is_absolute()
            and ".." not in Path(name).parts
            and not path.is_symlink()
        )
        value = path.read_bytes()
        assert (
            len(value) == row["bytes"] and sha(value) == row["sha256"]
        ), f"Changed frozen input: {name}"
        assert (
            sha(git_blob(root, manifest["frozen_commit"], name)) == row["sha256"]
        ), f"Frozen Git object mismatch: {name}"
    assert platform.python_version() == manifest["python"] == "3.11.14"
    assert manifest["package_versions"] == {
        name: importlib.metadata.version(name) for name in ("cvc5", "numpy")
    }
    assert manifest["package_versions"] == {"cvc5": "1.4.2", "numpy": "2.4.6"}
    env = json.loads((root / "sources/environment.json").read_text())
    for name, item in env["packages"].items():
        assert (
            sha(importlib.metadata.distribution(name).read_text("METADATA").encode())
            == item["metadata_sha256"]
        )
    assert sha(dafny.read_bytes()) == manifest["dafny_executable_sha256"]
    return manifest


def reserve_run(root, freeze_commit):
    folder = root / "results"
    folder.mkdir(exist_ok=True)
    if any(folder.iterdir()):
        raise FileExistsError(
            "Existing results are immutable; this run will not overwrite them."
        )
    with (folder / "run-lock.json").open("x") as stream:
        json.dump(
            {
                "scientific_commit": freeze_commit,
                "state": "allocated-before-first-search",
            },
            stream,
        )
        stream.write("\n")
