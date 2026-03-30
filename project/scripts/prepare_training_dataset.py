#!/usr/bin/env python3
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import tifffile


ROOT = Path("/Users/nik/Downloads/Новая папка")
PROJECT = ROOT / "project"
SOURCE = PROJECT / "annotations" / "by_image"
ID_LIST = ROOT / "annotation_id_list.txt"
OUT = PROJECT / "training_dataset_v1"


def read_ids() -> list[str]:
    return [x.strip() for x in ID_LIST.read_text(encoding="utf-8").splitlines() if x.strip()]


def normalize_channel(arr: np.ndarray) -> np.ndarray:
    arr = arr.astype(np.float32)
    lo, hi = np.percentile(arr, [1.0, 99.8])
    scale = max(hi - lo, 1e-6)
    arr = np.clip((arr - lo) / scale, 0.0, 1.0)
    return arr.astype(np.float32)


def make_binary_mask(arr: np.ndarray) -> np.ndarray:
    return (arr > 0).astype(np.uint8)


def write_split_files(ids: list[str]) -> None:
    splits_dir = OUT / "splits"
    splits_dir.mkdir(parents=True, exist_ok=True)

    train = [
        "01_001", "01_002", "01_003", "01_004", "01_005", "01_006",
        "04_001", "04_002", "04_003", "04_004", "04_005", "04_006",
        "07_001", "07_002", "07_003", "07_004",
        "08_001", "08_002", "08_003", "08_004",
    ]
    val = ["01_007", "04_007", "07_005", "08_005", "08_006"]
    test = ["01_008", "04_008", "07_006", "07_007", "08_007"]

    for name, split_ids in [("train", train), ("val", val), ("test", test)]:
        unknown = [x for x in split_ids if x not in ids]
        if unknown:
            raise RuntimeError(f"Unknown ids in {name}: {unknown}")
        (splits_dir / f"{name}.txt").write_text("\n".join(split_ids) + "\n", encoding="utf-8")


def main() -> int:
    ids = read_ids()

    for subdir in [
        OUT / "images",
        OUT / "masks" / "nuclei",
        OUT / "masks" / "nucleoli",
        OUT / "masks" / "cytoplasm",
        OUT / "masks" / "artifacts",
        OUT / "previews",
    ]:
        subdir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, str | int]] = []

    for image_id in ids:
        src = SOURCE / image_id
        gfp = tifffile.imread(src / f"{image_id}__00_GFP.tif")
        td = tifffile.imread(src / f"{image_id}__01_TD.tif")
        nuclei = tifffile.imread(src / f"{image_id}__nuclei_labels.tif")
        nucleoli = tifffile.imread(src / f"{image_id}__nucleoli_labels.tif")
        cytoplasm = tifffile.imread(src / f"{image_id}__cytoplasm_point.tif")
        artifacts = tifffile.imread(src / f"{image_id}__artifacts.tif")

        image = np.stack([normalize_channel(gfp), normalize_channel(td)], axis=-1)
        np.save(OUT / "images" / f"{image_id}.npy", image)

        tifffile.imwrite(OUT / "masks" / "nuclei" / f"{image_id}.tif", make_binary_mask(nuclei), photometric="minisblack")
        tifffile.imwrite(OUT / "masks" / "nucleoli" / f"{image_id}.tif", make_binary_mask(nucleoli), photometric="minisblack")
        tifffile.imwrite(OUT / "masks" / "cytoplasm" / f"{image_id}.tif", make_binary_mask(cytoplasm), photometric="minisblack")
        tifffile.imwrite(OUT / "masks" / "artifacts" / f"{image_id}.tif", make_binary_mask(artifacts), photometric="minisblack")

        rows.append(
            {
                "image_id": image_id,
                "height": int(gfp.shape[0]),
                "width": int(gfp.shape[1]),
                "nuclei_px": int((nuclei > 0).sum()),
                "nucleoli_px": int((nucleoli > 0).sum()),
                "cytoplasm_px": int((cytoplasm > 0).sum()),
                "artifacts_px": int((artifacts > 0).sum()),
            }
        )

    with (OUT / "metadata.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["image_id", "height", "width", "nuclei_px", "nucleoli_px", "cytoplasm_px", "artifacts_px"],
        )
        writer.writeheader()
        writer.writerows(rows)

    write_split_files(ids)
    print(OUT)
    print(f"prepared {len(ids)} samples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
