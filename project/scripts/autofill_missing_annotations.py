#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

import numpy as np
import tifffile
from scipy import ndimage as ndi
from skimage.draw import disk as draw_disk
from skimage.feature import peak_local_max
from skimage.filters import gaussian, threshold_otsu
from skimage.measure import label
from skimage.morphology import closing, convex_hull_image, dilation, disk, erosion, opening, remove_small_holes, remove_small_objects
from skimage.segmentation import expand_labels, relabel_sequential, watershed


ROOT = Path("/Users/nik/Downloads/Новая папка")
PROJECT = ROOT / "project"
BY_IMAGE = PROJECT / "annotations" / "by_image"
ID_LIST = ROOT / "annotation_id_list.txt"


def read_labels(path: Path, shape: tuple[int, int]) -> np.ndarray:
    if path.exists():
        return tifffile.imread(path).astype(np.uint16)
    return np.zeros(shape, dtype=np.uint16)


def is_empty_mask(path: Path, shape: tuple[int, int]) -> bool:
    arr = read_labels(path, shape)
    return arr.max() == 0


def save_mask(path: Path, arr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(path, arr.astype(np.uint16), photometric="minisblack")


def segment_nuclei(gfp: np.ndarray) -> np.ndarray:
    g = gaussian(gfp.astype(np.float32), sigma=2)
    fg = g[g > np.percentile(g, 35)]
    if fg.size == 0:
        return np.zeros_like(gfp, dtype=np.uint16)

    thr = threshold_otsu(fg)
    binary = g > thr
    binary = closing(binary, disk(2))
    binary = remove_small_holes(binary, area_threshold=512)
    binary = remove_small_objects(binary, min_size=2500)
    if not binary.any():
        return np.zeros_like(gfp, dtype=np.uint16)

    dist = ndi.distance_transform_edt(binary)
    coords = peak_local_max(dist, min_distance=30, threshold_abs=12, labels=binary)
    markers = np.zeros(binary.shape, dtype=np.int32)
    for i, (r, c) in enumerate(coords, start=1):
        markers[r, c] = i
    if markers.max() == 0:
        markers = label(binary)
    else:
        markers = label(markers > 0)

    labels = watershed(-dist, markers, mask=binary)
    filtered = np.zeros_like(labels, dtype=np.uint16)
    keep = 1
    for lab in np.unique(labels):
        if lab == 0:
            continue
        area = int((labels == lab).sum())
        if 3500 <= area <= 30000:
            filtered[labels == lab] = keep
            keep += 1
    filtered, _, _ = relabel_sequential(filtered)
    return filtered.astype(np.uint16)


def segment_nucleoli(gfp: np.ndarray, nuclei: np.ndarray) -> np.ndarray:
    gfp = gaussian(gfp.astype(np.float32), sigma=1)
    out = np.zeros_like(nuclei, dtype=np.uint16)
    for lab in np.unique(nuclei):
        if lab == 0:
            continue
        mask = nuclei == lab
        inner = erosion(mask, disk(8))
        if inner.sum() < 50:
            inner = erosion(mask, disk(4))
        if inner.sum() < 50:
            inner = mask
        vals = gfp[inner]
        if vals.size < 50:
            continue
        thr = np.percentile(vals, 86)
        cand = inner & (gfp >= thr)
        cand = closing(cand, disk(2))
        cand = opening(cand, disk(1))
        cand = remove_small_objects(cand, min_size=24)
        cc = label(cand)
        chosen = np.zeros_like(cand, dtype=bool)
        for sub_lab in np.unique(cc):
            if sub_lab == 0:
                continue
            comp = cc == sub_lab
            area = int(comp.sum())
            if not (18 <= area <= max(1200, mask.sum() // 3)):
                continue
            cy, cx = ndi.center_of_mass(comp)
            if np.isnan(cy) or np.isnan(cx):
                continue
            radius = int(np.clip(np.sqrt(area / np.pi) * 1.15, 4, 11))
            rr, cc_idx = draw_disk((cy, cx), radius, shape=comp.shape)
            blob = np.zeros_like(comp, dtype=bool)
            blob[rr, cc_idx] = True
            blob &= inner
            blob = closing(blob, disk(1))
            if blob.sum() >= 18:
                chosen |= blob
        out[chosen] = lab
    return out.astype(np.uint16)


def segment_cytoplasm(td: np.ndarray, nuclei: np.ndarray) -> np.ndarray:
    if nuclei.max() == 0:
        return np.zeros_like(nuclei, dtype=np.uint16)

    td_s = gaussian(td.astype(np.float32), sigma=2)
    strong_fg = td_s > np.percentile(td_s, 22)
    relaxed_fg = td_s > np.percentile(td_s, 12)
    strong_fg = closing(strong_fg, disk(6))
    strong_fg = remove_small_holes(strong_fg, area_threshold=4096)
    strong_fg = remove_small_objects(strong_fg, min_size=2500)
    relaxed_fg = closing(relaxed_fg, disk(10))
    relaxed_fg = remove_small_holes(relaxed_fg, area_threshold=8192)
    relaxed_fg = remove_small_objects(relaxed_fg, min_size=4000)
    foreground = strong_fg | relaxed_fg

    expanded = expand_labels(nuclei, distance=40).astype(np.uint16)
    cytoplasm = np.where(foreground, expanded, 0).astype(np.uint16)
    cytoplasm[nuclei > 0] = 0

    # If TD foreground is too fragmented, fall back to a fuller Voronoi ring.
    if (cytoplasm > 0).sum() < (nuclei > 0).sum():
        cytoplasm = expand_labels(nuclei, distance=36).astype(np.uint16)
        cytoplasm[nuclei > 0] = 0

    # Per-label cleanup with fuller, smoother masks closer to manual outlines.
    cleaned = np.zeros_like(cytoplasm, dtype=np.uint16)
    for lab in np.unique(cytoplasm):
        if lab == 0:
            continue
        mask = cytoplasm == lab
        nucleus = nuclei == lab
        seed = dilation(nucleus, disk(12))
        mask |= seed
        mask = closing(mask, disk(5))
        mask = remove_small_holes(mask, area_threshold=2048)
        if mask.any():
            mask = convex_hull_image(mask)
        mask = opening(mask, disk(2))
        mask = remove_small_objects(mask, min_size=2200)
        mask[nucleus] = False
        cleaned[mask] = lab
    return cleaned.astype(np.uint16)


def main() -> int:
    image_ids = [line.strip() for line in ID_LIST.read_text(encoding="utf-8").splitlines() if line.strip()]
    updated = []

    for image_id in image_ids:
        frame = BY_IMAGE / image_id
        gfp = tifffile.imread(frame / f"{image_id}__00_GFP.tif")
        td = tifffile.imread(frame / f"{image_id}__01_TD.tif")
        shape = gfp.shape

        nuclei_path = frame / f"{image_id}__nuclei_labels.tif"
        nucleoli_path = frame / f"{image_id}__nucleoli_labels.tif"
        cytoplasm_path = frame / f"{image_id}__cytoplasm_point.tif"

        nuclei = read_labels(nuclei_path, shape)
        if nuclei.max() == 0:
            nuclei = segment_nuclei(gfp)
            if nuclei.max() > 0:
                save_mask(nuclei_path, nuclei)
                updated.append((image_id, "nuclei"))

        nucleoli = read_labels(nucleoli_path, shape)
        if nucleoli.max() == 0 and nuclei.max() > 0:
            nucleoli = segment_nucleoli(gfp, nuclei)
            if nucleoli.max() > 0:
                save_mask(nucleoli_path, nucleoli)
                updated.append((image_id, "nucleoli"))

        cytoplasm = read_labels(cytoplasm_path, shape)
        if cytoplasm.max() == 0 and nuclei.max() > 0:
            cytoplasm = segment_cytoplasm(td, nuclei)
            if cytoplasm.max() > 0:
                save_mask(cytoplasm_path, cytoplasm)
                updated.append((image_id, "cytoplasm"))

    for image_id, layer in updated:
        print(f"updated {image_id}: {layer}")
    print(f"total updates: {len(updated)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
