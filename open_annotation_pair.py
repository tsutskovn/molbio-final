#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import napari
import tifffile


ROOT = Path("/Users/nik/Downloads/Новая папка")
EXPORTS = ROOT / "annotation_exports"
MASKS = ROOT / "cellpose_gfp"


def resolve_paths(image_id: str) -> tuple[Path, Path, Path]:
    pair_dir = EXPORTS / image_id
    gfp = pair_dir / f"{image_id}__00_GFP.tif"
    td = pair_dir / f"{image_id}__01_TD.tif"
    mask = MASKS / f"{image_id}__00_GFP_masks.tif"

    missing = [str(path) for path in (gfp, td, mask) if not path.exists()]
    if missing:
        raise SystemExit("Missing files:\n" + "\n".join(missing))
    return gfp, td, mask


def main() -> int:
    parser = argparse.ArgumentParser(description="Open one annotation trio in napari")
    parser.add_argument("image_id", help="Example: 01_001")
    args = parser.parse_args()

    gfp, td, mask = resolve_paths(args.image_id)

    viewer = napari.Viewer(title=f"Annotation: {args.image_id}")
    viewer.open(str(gfp), name="GFP")
    viewer.open(str(td), name="TD")
    viewer.add_labels(tifffile.imread(mask), name="nuclei_masks")
    napari.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
