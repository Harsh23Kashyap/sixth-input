"""Check the public scientific snapshot without claiming a native-tool rerun."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "freeze.json").read_text())
assert len(manifest["files"]) == 42
for row in manifest["files"]:
    path = ROOT / row["path"]
    assert not path.is_symlink() and ".." not in Path(row["path"]).parts
    content = path.read_bytes()
    assert len(content) == row["bytes"]
    assert hashlib.sha256(content).hexdigest() == row["sha256"]
    committed = subprocess.run(
        ["git", "show", f"{manifest['frozen_commit']}:{row['path']}"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout
    assert hashlib.sha256(committed).hexdigest() == row["sha256"]
print(
    f"Verified all 42 scientific files and committed blobs at {manifest['frozen_commit']}; no compiler or search rerun."
)
