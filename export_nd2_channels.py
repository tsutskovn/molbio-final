#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import nd2
import numpy as np
import tifffile
from PIL import Image, ImageOps


def normalize_preview(channel: np.ndarray) -> Image.Image:
    arr = channel.astype(np.float32)
    lo, hi = np.percentile(arr, [1, 99.8])
    scale = max(hi - lo, 1e-6)
    arr = np.clip((arr - lo) / scale, 0, 1)
    arr8 = (arr * 255).astype(np.uint8)
    return ImageOps.autocontrast(Image.fromarray(arr8, mode="L"))


def export_file(path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    base = path.stem

    with nd2.ND2File(path) as f:
        data = f.asarray()
        channel_names = [ch.channel.name or f"C{i}" for i, ch in enumerate(f.metadata.channels)]

    if data.ndim != 3:
        raise ValueError(f"{path.name}: expected shape (C, Y, X), got {data.shape}")

    channel_paths: list[Path] = []
    for idx, channel_name in enumerate(channel_names):
        safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in channel_name)
        out_path = out_dir / f"{base}__{idx:02d}_{safe_name}.tif"
        tifffile.imwrite(out_path, data[idx], photometric="minisblack")
        channel_paths.append(out_path)

    previews = [normalize_preview(data[idx]) for idx in range(len(channel_names))]
    width = sum(img.width for img in previews)
    height = max(img.height for img in previews)
    canvas = Image.new("L", (width, height))
    x = 0
    for img in previews:
        canvas.paste(img, (x, 0))
        x += img.width
    canvas.save(out_dir / f"{base}__preview.png")

    summary_path = out_dir / f"{base}__channels.txt"
    summary_lines = [f"{idx}: {name}" for idx, name in enumerate(channel_names)]
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Export ND2 channels to TIFF for annotation.")
    parser.add_argument("input_dir", type=Path, help="Folder with ND2 files")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("annotation_exports"),
        help="Where exported TIFF files should be written",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of ND2 files to export",
    )
    args = parser.parse_args()

    nd2_files = sorted(args.input_dir.glob("*.nd2"))
    if args.limit is not None:
        nd2_files = nd2_files[: args.limit]

    if not nd2_files:
        raise SystemExit(f"No ND2 files found in {args.input_dir}")

    for path in nd2_files:
        export_file(path, args.output_dir / path.stem)
        print(f"exported {path.name}")

    print(f"done: {len(nd2_files)} files -> {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
