#!/usr/bin/env python3
"""Export the merge-base version of changed files, as the baseline for metrics.

  baseline.py --trunk BRANCH --out DIR [--root DIR] FILE...

Writes each FILE as it was at merge-base(BRANCH, HEAD) under DIR, keeping its path.
Prints one line per file: `base <path>`, or `new <path>` when the file did not exist there.
Exit status: 0 ok, 2 usage error.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trunk", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--root", default=".", type=Path)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    base = subprocess.run(["git", "-C", str(args.root), "merge-base", args.trunk, "HEAD"], capture_output=True, text=True)
    if base.returncode != 0:
        print(f"baseline: no merge base of {args.trunk} and HEAD in {args.root}", file=sys.stderr)
        return 2
    sha = base.stdout.strip()
    for name in args.files:
        blob = subprocess.run(["git", "-C", str(args.root), "show", f"{sha}:{name}"], capture_output=True)
        if blob.returncode != 0:
            print(f"new {name}")
            continue
        target = args.out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob.stdout)
        print(f"base {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
