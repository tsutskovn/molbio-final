#!/usr/bin/env python3
from __future__ import annotations

import csv
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import closing, dilation, disk, opening, remove_small_holes, remove_small_objects


ROOT = Path("/Users/nik/Downloads/Новая папка")
PROJECT = ROOT / "project"
ANNOTATIONS = PROJECT / "annotations" / "by_image"
NUCLEI_DIR = PROJECT / "cellpose" / "nuclei"
CYTO_DIR = PROJECT / "cellpose" / "cytoplasm"
PROCESSED = PROJECT / "annotations" / "processed"
ID_LIST = ROOT / "annotation_id_list.txt"

warnings.filterwarnings("ignore", category=FutureWarning)


@dataclass
class FrameResult:
    image_id: str
    nuclei_source: str
    cytoplasm_source: str
    background_source: str
    nuclei_nonzero: int
    nucleoli_nonzero: int
    cytoplasm_nonzero: int
    background_nonzero: int
    corrected_nuclei_nonzero: int
    corrected_cytoplasm_nonzero: int
    notes: str


def read_tif_or_zeros(path: Path, shape: tuple[int, int] | None = None) -> np.ndarray:
    if path.exists():
        return tifffile.imread(path).astype(np.uint16)
    if shape is None:
        raise FileNotFoundError(path)
    return np.zeros(shape, dtype=np.uint16)


def read_cellpose_seg(path: Path, shape: tuple[int, int]) -> np.ndarray:
    if not path.exists():
        return np.zeros(shape, dtype=np.uint16)
    data = np.load(path, allow_pickle=True).item()
    masks = data.get("masks")
    if masks is None:
        return np.zeros(shape, dtype=np.uint16)
    return np.asarray(masks, dtype=np.uint16)


def load_nuclei(image_id: str, frame_dir: Path, shape: tuple[int, int]) -> tuple[np.ndarray, str]:
    manual = frame_dir / f"{image_id}__nuclei_labels.tif"
    if manual.exists():
        arr = tifffile.imread(manual).astype(np.uint16)
        if arr.max() > 0:
            return arr, "manual"
    masks_tif = NUCLEI_DIR / f"{image_id}__00_GFP_masks.tif"
    if masks_tif.exists():
        arr = tifffile.imread(masks_tif).astype(np.uint16)
        if arr.max() > 0:
            return arr, "cellpose_nuclei_tif"
    seg_npy = NUCLEI_DIR / f"{image_id}__00_GFP_seg.npy"
    arr = read_cellpose_seg(seg_npy, shape)
    if arr.max() > 0:
        return arr, "cellpose_nuclei_seg"
    return np.zeros(shape, dtype=np.uint16), "missing"


def load_cytoplasm(image_id: str, frame_dir: Path, shape: tuple[int, int]) -> tuple[np.ndarray, str]:
    manual = frame_dir / f"{image_id}__cytoplasm_point.tif"
    if manual.exists():
        arr = tifffile.imread(manual).astype(np.uint16)
        if arr.max() > 0:
            return arr, "manual"
    seg_npy = CYTO_DIR / f"{image_id}__00_GFP_seg.npy"
    arr = read_cellpose_seg(seg_npy, shape)
    if arr.max() > 0:
        return arr, "cellpose_cytoplasm_seg"
    return np.zeros(shape, dtype=np.uint16), "missing"


def _component_centroid(mask: np.ndarray) -> tuple[float, float]:
    cy, cx = ndi.center_of_mass(mask)
    if np.isnan(cy) or np.isnan(cx):
        coords = np.argwhere(mask)
        if coords.size == 0:
            return 0.0, 0.0
        cy, cx = coords.mean(axis=0)
    return float(cy), float(cx)


def _assign_component_to_nucleus(comp: np.ndarray, nuclei: np.ndarray, nuclei_centroids: dict[int, tuple[float, float]]) -> int:
    overlapping = nuclei[comp]
    overlapping = overlapping[overlapping > 0]
    if overlapping.size > 0:
        return int(np.bincount(overlapping).argmax())

    dilated = dilation(comp, disk(8))
    overlapping = nuclei[dilated]
    overlapping = overlapping[overlapping > 0]
    if overlapping.size > 0:
        return int(np.bincount(overlapping).argmax())

    cy, cx = _component_centroid(comp)
    best_lab = 0
    best_dist = None
    for lab, (ny, nx) in nuclei_centroids.items():
        dist = (cy - ny) ** 2 + (cx - nx) ** 2
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_lab = lab
    return best_lab


def build_nuclei_centroids(nuclei: np.ndarray) -> dict[int, tuple[float, float]]:
    out: dict[int, tuple[float, float]] = {}
    for lab in np.unique(nuclei):
        if lab == 0:
            continue
        out[int(lab)] = _component_centroid(nuclei == lab)
    return out


def component_associations(mask: np.ndarray, nuclei: np.ndarray, compartment: str) -> list[dict[str, float | int | str]]:
    if mask.max() == 0 or nuclei.max() == 0:
        return []
    nuclei_centroids = build_nuclei_centroids(nuclei)
    rows: list[dict[str, float | int | str]] = []
    cc, count = ndi.label(mask > 0)
    for comp_id in range(1, count + 1):
        comp = cc == comp_id
        area = int(comp.sum())
        if area < 1:
            continue
        nucleus_label = _assign_component_to_nucleus(comp, nuclei, nuclei_centroids)
        cy, cx = _component_centroid(comp)
        ny, nx = nuclei_centroids.get(nucleus_label, (np.nan, np.nan))
        dist = float(np.hypot(cy - ny, cx - nx)) if nucleus_label in nuclei_centroids else np.nan
        rows.append(
            {
                "compartment": compartment,
                "component_id": comp_id,
                "assigned_nucleus_label": int(nucleus_label),
                "component_area_px": area,
                "component_centroid_y": cy,
                "component_centroid_x": cx,
                "nucleus_centroid_y": ny,
                "nucleus_centroid_x": nx,
                "center_distance_px": dist,
            }
        )
    return rows


def zero_overlap(base: np.ndarray, mask: np.ndarray) -> np.ndarray:
    result = base.astype(np.uint16, copy=True)
    result[mask > 0] = 0
    return result


def generate_background(gfp: np.ndarray, td: np.ndarray, exclusion: np.ndarray) -> tuple[np.ndarray, str]:
    gfp_s = ndi.gaussian_filter(gfp.astype(np.float32), sigma=2)
    dark_thr = float(np.percentile(gfp_s, 5))
    dark = gfp_s <= dark_thr
    dark = opening(dark, disk(1))
    dark = closing(dark, disk(1))
    dark = remove_small_objects(dark, min_size=24)

    labeled, count = ndi.label(dark)
    if count > 0:
        scored: list[tuple[float, int]] = []
        for lab in range(1, count + 1):
            comp = labeled == lab
            area = int(comp.sum())
            if area < 24:
                continue
            mean_val = float(gfp_s[comp].mean())
            scored.append((mean_val, lab))
        scored.sort(key=lambda x: x[0])
        keep = np.zeros_like(dark, dtype=bool)
        kept = 0
        for _, lab in scored:
            comp = labeled == lab
            keep |= comp
            kept += 1
            if keep.sum() >= 800 or kept >= 12:
                break
        keep = dilation(keep, disk(1))
        keep = remove_small_holes(keep, area_threshold=32)
        if keep.any():
            return keep.astype(np.uint16), "auto_gfp_darkest_islands"

    relaxed_thr = float(np.percentile(gfp_s, 8))
    relaxed = gfp_s <= relaxed_thr
    relaxed = opening(relaxed, disk(1))
    relaxed = remove_small_objects(relaxed, min_size=24)
    if relaxed.any():
        return relaxed.astype(np.uint16), "auto_gfp_darkest_relaxed"

    return np.zeros_like(gfp, dtype=np.uint16), "missing"


def normalize_uint8(image: np.ndarray, lower_q: float = 1.0, upper_q: float = 99.5) -> np.ndarray:
    arr = image.astype(np.float32)
    lo, hi = np.percentile(arr, [lower_q, upper_q])
    scale = max(hi - lo, 1e-6)
    arr = np.clip((arr - lo) / scale, 0, 1)
    return (arr * 255).astype(np.uint8)


def overlay_preview(gfp: np.ndarray, nuclei: np.ndarray, nucleoli: np.ndarray, cytoplasm: np.ndarray, out_path: Path) -> None:
    base = normalize_uint8(gfp)
    rgb = np.stack([base, base, base], axis=-1)

    # Order overlays from broad to narrow so inner compartments remain visible.
    cyt_mask = cytoplasm > 0
    nuc_mask = nuclei > 0
    nucl_mask = nucleoli > 0

    rgb[cyt_mask] = (0.55 * rgb[cyt_mask] + 0.45 * np.array([80, 220, 180])).astype(np.uint8)
    rgb[nuc_mask] = (0.45 * rgb[nuc_mask] + 0.55 * np.array([180, 160, 255])).astype(np.uint8)
    rgb[nucl_mask] = (0.35 * rgb[nucl_mask] + 0.65 * np.array([210, 90, 50])).astype(np.uint8)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(out_path)


def save_if_nonempty(path: Path, arr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(path, arr.astype(np.uint16), photometric="minisblack")


def process_frame(image_id: str) -> FrameResult:
    frame_dir = ANNOTATIONS / image_id
    gfp = tifffile.imread(frame_dir / f"{image_id}__00_GFP.tif")
    td = tifffile.imread(frame_dir / f"{image_id}__01_TD.tif")
    shape = gfp.shape

    nuclei, nuclei_source = load_nuclei(image_id, frame_dir, shape)
    raw_nucleoli = read_tif_or_zeros(frame_dir / f"{image_id}__nucleoli_labels.tif", shape)
    raw_cytoplasm, cytoplasm_source = load_cytoplasm(image_id, frame_dir, shape)
    background = read_tif_or_zeros(frame_dir / f"{image_id}__background.tif", shape)
    artifacts = read_tif_or_zeros(frame_dir / f"{image_id}__artifacts.tif", shape)

    nucleoli_rows = component_associations(raw_nucleoli, nuclei, "nucleoli")
    cytoplasm_rows = component_associations(raw_cytoplasm, nuclei, "cytoplasm")
    corrected_nuclei = zero_overlap(nuclei, raw_nucleoli)
    corrected_cytoplasm = raw_cytoplasm.astype(np.uint16, copy=True)
    corrected_cytoplasm = zero_overlap(corrected_cytoplasm, nuclei)
    corrected_cytoplasm = zero_overlap(corrected_cytoplasm, raw_nucleoli)
    corrected_cytoplasm = zero_overlap(corrected_cytoplasm, artifacts)

    background_source = "manual"
    if background.max() == 0:
        background, background_source = generate_background(gfp, td, corrected_cytoplasm + corrected_nuclei + artifacts)

    out_dir = PROCESSED / image_id
    save_if_nonempty(out_dir / f"{image_id}__nuclei_corrected.tif", corrected_nuclei)
    save_if_nonempty(out_dir / f"{image_id}__nucleoli_labels.tif", raw_nucleoli)
    save_if_nonempty(out_dir / f"{image_id}__cytoplasm_corrected.tif", corrected_cytoplasm)
    save_if_nonempty(out_dir / f"{image_id}__background.tif", background)
    save_if_nonempty(out_dir / f"{image_id}__artifacts.tif", artifacts)
    overlay_preview(gfp, corrected_nuclei, raw_nucleoli, corrected_cytoplasm, out_dir / f"{image_id}__overlay.png")

    assoc_path = out_dir / f"{image_id}__associations.csv"
    with assoc_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "compartment",
                "component_id",
                "assigned_nucleus_label",
                "component_area_px",
                "component_centroid_y",
                "component_centroid_x",
                "nucleus_centroid_y",
                "nucleus_centroid_x",
                "center_distance_px",
            ],
        )
        writer.writeheader()
        for row in nucleoli_rows + cytoplasm_rows:
            writer.writerow(row)

    notes = []
    if nuclei.max() == 0:
        notes.append("missing_nuclei")
    if raw_nucleoli.max() == 0:
        notes.append("missing_nucleoli")
    if raw_cytoplasm.max() == 0:
        notes.append("missing_cytoplasm")
    if background.max() == 0:
        notes.append("missing_background")
    if nuclei.max() > 0 and corrected_nuclei.max() == 0:
        notes.append("empty_nuclei_after_subtraction")
    if raw_cytoplasm.max() > 0 and corrected_cytoplasm.max() == 0:
        notes.append("empty_cytoplasm_after_cleanup")

    return FrameResult(
        image_id=image_id,
        nuclei_source=nuclei_source,
        cytoplasm_source=cytoplasm_source,
        background_source=background_source,
        nuclei_nonzero=int((nuclei > 0).sum()),
        nucleoli_nonzero=int((raw_nucleoli > 0).sum()),
        cytoplasm_nonzero=int((raw_cytoplasm > 0).sum()),
        background_nonzero=int((background > 0).sum()),
        corrected_nuclei_nonzero=int((corrected_nuclei > 0).sum()),
        corrected_cytoplasm_nonzero=int((corrected_cytoplasm > 0).sum()),
        notes=",".join(notes),
    )


def main() -> int:
    image_ids = [line.strip() for line in ID_LIST.read_text(encoding="utf-8").splitlines() if line.strip()]
    results = [process_frame(image_id) for image_id in image_ids]

    PROCESSED.mkdir(parents=True, exist_ok=True)
    summary_path = PROCESSED / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "image_id",
                "nuclei_source",
                "cytoplasm_source",
                "background_source",
                "nuclei_nonzero",
                "nucleoli_nonzero",
                "cytoplasm_nonzero",
                "background_nonzero",
                "corrected_nuclei_nonzero",
                "corrected_cytoplasm_nonzero",
                "notes",
            ]
        )
        for r in results:
            writer.writerow(
                [
                    r.image_id,
                    r.nuclei_source,
                    r.cytoplasm_source,
                    r.background_source,
                    r.nuclei_nonzero,
                    r.nucleoli_nonzero,
                    r.cytoplasm_nonzero,
                    r.background_nonzero,
                    r.corrected_nuclei_nonzero,
                    r.corrected_cytoplasm_nonzero,
                    r.notes,
                ]
            )

    print(f"wrote {summary_path}")
    review_path = PROCESSED / "review_needed.txt"
    with review_path.open("w", encoding="utf-8") as f:
        for r in results:
            if r.notes:
                f.write(f"{r.image_id}: {r.notes}\n")

    done = sum(1 for r in results if not r.notes)
    core_ready = sum(1 for r in results if "missing_nuclei" not in r.notes and "missing_nucleoli" not in r.notes and "missing_cytoplasm" not in r.notes)
    print(f"frames without missing components: {done}/{len(results)}")
    print(f"frames with core compartments present: {core_ready}/{len(results)}")
    print(f"wrote {review_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
