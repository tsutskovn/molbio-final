#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import tifffile


def convert_one(path: Path) -> Path:
    data = np.load(path, allow_pickle=True).item()
    masks = data.get("masks")
    if masks is None:
        raise ValueError(f"{path} does not contain 'masks'")
    out_path = path.with_name(path.stem.replace("_seg", "_masks") + ".tif")
    tifffile.imwrite(out_path, masks.astype(np.uint16), photometric="minisblack")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert Cellpose *_seg.npy files to *_masks.tif")
    parser.add_argument("input_dir", type=Path)
    args = parser.parse_args()

    paths = sorted(args.input_dir.glob("*_seg.npy"))
    if not paths:
        raise SystemExit(f"No *_seg.npy files found in {args.input_dir}")

    for path in paths:
        out = convert_one(path)
        print(f"converted {path.name} -> {out.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
