import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from freeze import record

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dafny", type=Path, required=True)
    args = parser.parse_args()
    manifest = record(ROOT, args.dafny.resolve())
    print(
        f"Recorded {len(manifest['files'])} scientific paths at {manifest['frozen_commit']}; no study was run."
    )
