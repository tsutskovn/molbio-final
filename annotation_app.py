#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import napari
import numpy as np
import tifffile
from magicgui import magicgui
from qtpy.QtWidgets import QLabel, QVBoxLayout, QWidget
from skimage.segmentation import expand_labels


ROOT = Path("/Users/nik/Downloads/Новая папка")
PROJECT_DIR = ROOT / "project"
EXPORTS_DIR = PROJECT_DIR / "annotations" / "by_image"
GFP_DIR = PROJECT_DIR / "channels" / "gfp"
MASKS_DIR = PROJECT_DIR / "cellpose" / "nuclei"
PROCESSED_DIR = PROJECT_DIR / "annotations" / "processed"
ID_LIST_PATH = ROOT / "annotation_id_list.txt"


@dataclass(frozen=True)
class FramePaths:
    image_id: str
    frame_dir: Path
    gfp: Path
    td: Path
    nuclei_seed: Path
    nuclei_seed_seg: Path
    cytoplasm_seed: Path
    nuclei_labels: Path
    nucleoli_labels: Path
    cytoplasm_point: Path
    background: Path
    artifacts: Path


def load_id_list() -> list[str]:
    return [line.strip() for line in ID_LIST_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_paths(image_id: str) -> FramePaths:
    frame_dir = EXPORTS_DIR / image_id
    return FramePaths(
        image_id=image_id,
        frame_dir=frame_dir,
        gfp=GFP_DIR / f"{image_id}__00_GFP.tif",
        td=frame_dir / f"{image_id}__01_TD.tif",
        nuclei_seed=MASKS_DIR / f"{image_id}__00_GFP_masks.tif",
        nuclei_seed_seg=GFP_DIR / f"{image_id}__00_GFP_seg.npy",
        cytoplasm_seed=GFP_DIR / f"{image_id}__00_GFP_seg.npy",
        nuclei_labels=frame_dir / f"{image_id}__nuclei_labels.tif",
        nucleoli_labels=frame_dir / f"{image_id}__nucleoli_labels.tif",
        cytoplasm_point=frame_dir / f"{image_id}__cytoplasm_point.tif",
        background=frame_dir / f"{image_id}__background.tif",
        artifacts=frame_dir / f"{image_id}__artifacts.tif",
    )


def read_image(path: Path) -> np.ndarray:
    return tifffile.imread(path)


def read_labels(path: Path, fallback_shape: tuple[int, int]) -> np.ndarray:
    if path.exists():
        return tifffile.imread(path).astype(np.uint16)
    return np.zeros(fallback_shape, dtype=np.uint16)


def read_cellpose_seg_masks(path: Path, fallback_shape: tuple[int, int]) -> np.ndarray:
    if not path.exists():
        return np.zeros(fallback_shape, dtype=np.uint16)
    data = np.load(path, allow_pickle=True).item()
    masks = data.get("masks")
    if masks is None:
        return np.zeros(fallback_shape, dtype=np.uint16)
    return np.asarray(masks, dtype=np.uint16)


class AnnotationSession:
    def __init__(self, viewer: napari.Viewer, ids: list[str], start_index: int, use_processed: bool = False) -> None:
        self.viewer = viewer
        self.ids = ids
        self.index = start_index
        self.current: FramePaths | None = None
        self.use_processed = use_processed

        self.status_label = QLabel("")
        self.help_label = QLabel(
            "Paint/Edit labels, then click Save or Next. Next/Prev auto-save the current frame."
        )

        @magicgui(
            auto_call=False,
            save={"text": "Save"},
            prev={"text": "Prev"},
            next_={"text": "Next"},
        )
        def controls(save=False, prev=False, next_=False):  # type: ignore[no-redef]
            if save:
                self.save_current()
            elif prev:
                self.step(-1)
            elif next_:
                self.step(1)

        self.controls = controls

        container = QWidget()
        layout = QVBoxLayout()
        layout.addWidget(self.status_label)
        layout.addWidget(self.help_label)
        layout.addWidget(self.controls.native)
        container.setLayout(layout)
        self.viewer.window.add_dock_widget(container, area="right", name="Annotator")

        self.viewer.bind_key("Ctrl-S", lambda _: self.save_current(), overwrite=True)
        self.viewer.bind_key("Meta-S", lambda _: self.save_current(), overwrite=True)
        self.viewer.bind_key("Ctrl-Right", lambda _: self.step(1), overwrite=True)
        self.viewer.bind_key("Meta-Right", lambda _: self.step(1), overwrite=True)
        self.viewer.bind_key("Ctrl-Left", lambda _: self.step(-1), overwrite=True)
        self.viewer.bind_key("Meta-Left", lambda _: self.step(-1), overwrite=True)

        self.load_current()

    def set_status(self, extra: str = "") -> None:
        image_id = self.ids[self.index]
        base = f"{self.index + 1}/{len(self.ids)}: {image_id}"
        self.status_label.setText(f"{base} {extra}".strip())

    def clear_layers(self) -> None:
        for layer in list(self.viewer.layers):
            self.viewer.layers.remove(layer)

    def load_current(self) -> None:
        image_id = self.ids[self.index]
        paths = build_paths(image_id)
        self.current = paths

        self.clear_layers()

        gfp = read_image(paths.gfp)
        td = read_image(paths.td)
        processed_dir = PROCESSED_DIR / image_id

        nuclei_path = processed_dir / f"{image_id}__nuclei_corrected.tif" if self.use_processed else paths.nuclei_labels
        cytoplasm_path = processed_dir / f"{image_id}__cytoplasm_corrected.tif" if self.use_processed else paths.cytoplasm_point
        nucleoli_path = processed_dir / f"{image_id}__nucleoli_labels.tif" if self.use_processed else paths.nucleoli_labels
        artifacts_path = processed_dir / f"{image_id}__artifacts.tif" if self.use_processed else paths.artifacts

        nuclei = read_labels(nuclei_path, gfp.shape)
        if nuclei.max() == 0 and paths.nuclei_seed.exists():
            nuclei = tifffile.imread(paths.nuclei_seed).astype(np.uint16)
        if nuclei.max() == 0:
            nuclei = read_cellpose_seg_masks(paths.nuclei_seed_seg, gfp.shape)

        nucleoli = read_labels(nucleoli_path, gfp.shape)
        cytoplasm = read_labels(cytoplasm_path, gfp.shape)
        if cytoplasm.max() == 0:
            cytoplasm = read_cellpose_seg_masks(paths.cytoplasm_seed, gfp.shape)
        if cytoplasm.max() > 0:
            cytoplasm = cytoplasm.astype(np.uint16, copy=True)
            if not self.use_processed:
                cytoplasm[nuclei > 0] = 0
        artifacts = read_labels(artifacts_path, gfp.shape)

        self.viewer.add_image(gfp, name="GFP", colormap="gray", blending="additive")
        self.viewer.add_image(td, name="TD", colormap="yellow", blending="additive", opacity=0.35)
        self.viewer.add_labels(nuclei, name="nuclei", opacity=0.30)
        self.viewer.add_labels(nucleoli, name="nucleoli", opacity=0.60)
        self.viewer.add_labels(cytoplasm, name="cytoplasm", opacity=0.40)
        self.viewer.add_labels(artifacts, name="artifacts", opacity=0.45)

        self.viewer.layers["GFP"].contrast_limits = np.percentile(gfp, [1, 99.8])
        self.viewer.layers["TD"].contrast_limits = np.percentile(td, [1, 99.8])
        self.viewer.layers.selection.active = self.viewer.layers["nucleoli"]
        self.set_status()

    def save_labels_layer(self, layer_name: str, out_path: Path) -> None:
        data = self.viewer.layers[layer_name].data.astype(np.uint16)
        tifffile.imwrite(out_path, data, photometric="minisblack")

    def save_current(self) -> None:
        if self.current is None:
            return
        self.save_labels_layer("nuclei", self.current.nuclei_labels)
        self.save_labels_layer("nucleoli", self.current.nucleoli_labels)
        self.save_labels_layer("cytoplasm", self.current.cytoplasm_point)
        self.save_labels_layer("artifacts", self.current.artifacts)
        self.set_status("(saved)")

    def step(self, delta: int) -> None:
        new_index = self.index + delta
        if new_index < 0 or new_index >= len(self.ids):
            self.set_status("(end of list)")
            return
        self.save_current()
        self.index = new_index
        self.load_current()


def main() -> int:
    parser = argparse.ArgumentParser(description="Open the project annotator in napari")
    parser.add_argument("--start", type=int, default=1, help="1-based index into annotation_id_list.txt")
    parser.add_argument("--processed", action="store_true", help="Open processed/corrected masks for review")
    args = parser.parse_args()

    ids = load_id_list()
    start_index = max(0, min(len(ids) - 1, args.start - 1))

    viewer = napari.Viewer(title="Microscopy Annotator")
    AnnotationSession(viewer, ids, start_index, use_processed=args.processed)
    napari.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
