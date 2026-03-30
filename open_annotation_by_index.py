#!/usr/bin/env python3
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


ROOT = Path("/Users/nik/Downloads/Новая папка")
ID_LIST = ROOT / "annotation_id_list.txt"
OPEN_SCRIPT = ROOT / "open_annotation_pair.command"


def load_ids() -> list[str]:
    return [line.strip() for line in ID_LIST.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Open annotation pair by 1-based index from annotation_id_list.txt")
    parser.add_argument("index", type=int, help="1-based index in annotation_id_list.txt")
    args = parser.parse_args()

    ids = load_ids()
    if args.index < 1 or args.index > len(ids):
        raise SystemExit(f"Index out of range: 1..{len(ids)}")

    image_id = ids[args.index - 1]
    print(f"Opening {args.index}/{len(ids)}: {image_id}")
    subprocess.run([str(OPEN_SCRIPT), image_id], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
