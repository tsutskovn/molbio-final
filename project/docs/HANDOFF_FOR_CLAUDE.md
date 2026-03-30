# Project Handoff for Claude

## 1. Current Goal

This project is a microscopy segmentation + quantification workflow for paired images:

- one image/channel is used to better see boundaries/structure
- one image/channel is used to measure fluorescence

The biological compartments of interest are:

1. `nucleus`
2. `nucleoli`
3. `cytoplasm`
4. `background` (for intensity normalization only; no longer a manual annotation target)

At the current stage, the user has manually annotated the masks and wants the data preserved safely. The next major step after this handoff is fluorescence quantification, not more aggressive mask editing.

## 2. Critical Source of Truth

### Editable ground-truth masks

The **only source of truth** for the user’s current manual annotations is:

- [/Users/nik/Downloads/Новая папка/project/annotations/by_image](/Users/nik/Downloads/Новая%20папка/project/annotations/by_image)

This is what the user edited in the annotator.

Each image folder contains files like:

- `__00_GFP.tif`
- `__01_TD.tif`
- `__nuclei_labels.tif`
- `__nucleoli_labels.tif`
- `__cytoplasm_point.tif`
- `__artifacts.tif`

Important:

- `cytoplasm_point.tif` is a legacy filename.
- It currently stores the **full editable cytoplasm mask**, not a single point.

### Snapshot of the current state

A frozen snapshot of the user-edited annotation set was created here:

- [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843)
- zip archive: [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843.zip](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843.zip)
- manifest: [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843/manifest.csv](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843/manifest.csv)

If there is any uncertainty later, this snapshot is the safest checkpoint to compare against.

## 3. Current Working State of Masks

As of the latest accepted step, the following operation was applied directly to the editable `by_image` masks:

- from `cytoplasm`, subtract `nuclei` and `nucleoli`
- from `nuclei`, subtract `nucleoli`

This was done carefully per image folder so files from one image were only combined with masks from the same image.

Backup before subtraction:

- [/Users/nik/Downloads/Новая папка/project/_backup_before_subtraction_20260330_171134](/Users/nik/Downloads/Новая%20папка/project/_backup_before_subtraction_20260330_171134)
- manifest: [/Users/nik/Downloads/Новая папка/project/_backup_before_subtraction_20260330_171134/manifest.csv](/Users/nik/Downloads/Новая%20папка/project/_backup_before_subtraction_20260330_171134/manifest.csv)

This means:

- current `by_image` masks are already closer to final measurement masks
- if you need the pre-subtraction versions, they exist in the backup above

## 4. User Preferences That Were Learned the Hard Way

These are important. Do not ignore them.

### 4.1 Do not over-edit mask geometry

The user strongly prefers:

- no aggressive smoothing
- no shape beautification
- no automatic “rounding”
- no expansion/shrinking
- no rescue from Cellpose if it changes geometry

The user explicitly rejected:

- turning cytoplasm into thin rings by extra subtraction/display logic
- converting cytoplasm IDs to a single label just to encode associations
- any “improvements” that visually alter their masks

If you need associations, compute them in metadata/CSV, not by changing mask geometry.

### 4.2 `by_image` is for editing, `processed` is expendable

The user wants to edit:

- [/Users/nik/Downloads/Новая папка/project/annotations/by_image](/Users/nik/Downloads/Новая%20папка/project/annotations/by_image)

Do not treat `processed` as the master dataset.

`processed` was used many times as an experimental output space and is not what the user trusts for manual work.

### 4.3 Background should not be manually annotated anymore

The user concluded that:

- manual background annotation is not worth the effort
- background should be computed algorithmically later during quantification

The background layer was removed from the annotator UI.

### 4.4 Nucleoli and cytoplasm association

The user wanted:

- `nucleoli` associated with the correct nucleus
- `cytoplasm` associated with the correct cell
- association by spatial logic, especially distance if labels are mixed

But the user does **not** want the visible masks altered just to encode this.

Best future approach:

- leave masks visually as-is
- compute associations into a CSV
- use those associations during quantification

## 5. File and Folder Map

### Root workspace

- [/Users/nik/Downloads/Новая папка](/Users/nik/Downloads/Новая%20папка)

### Main code / launchers

- annotator app: [/Users/nik/Downloads/Новая папка/annotation_app.py](/Users/nik/Downloads/Новая%20папка/annotation_app.py)
- annotator launcher: [/Users/nik/Downloads/Новая папка/start_annotator.sh](/Users/nik/Downloads/Новая%20папка/start_annotator.sh)
- image id list: [/Users/nik/Downloads/Новая папка/annotation_id_list.txt](/Users/nik/Downloads/Новая%20папка/annotation_id_list.txt)

### Project structure

- project root: [/Users/nik/Downloads/Новая папка/project](/Users/nik/Downloads/Новая%20папка/project)
- editable annotations: [/Users/nik/Downloads/Новая папка/project/annotations/by_image](/Users/nik/Downloads/Новая%20папка/project/annotations/by_image)
- processed outputs: [/Users/nik/Downloads/Новая папка/project/annotations/processed](/Users/nik/Downloads/Новая%20папка/project/annotations/processed)
- scripts: [/Users/nik/Downloads/Новая папка/project/scripts](/Users/nik/Downloads/Новая%20папка/project/scripts)

### Cellpose-related folders

- nuclei seeds: [/Users/nik/Downloads/Новая папка/project/cellpose/nuclei](/Users/nik/Downloads/Новая%20папка/project/cellpose/nuclei)
- cytoplasm seeds: [/Users/nik/Downloads/Новая папка/project/cellpose/cytoplasm](/Users/nik/Downloads/Новая%20папка/project/cellpose/cytoplasm)

These were useful historically, but future work should be careful not to overwrite user masks from them.

## 6. Current Annotator Behavior

The annotator currently opens the editable dataset from `by_image`.

Launch:

```bash
cd "/Users/nik/Downloads/Новая папка"
zsh start_annotator.sh 1
```

What it loads:

- `GFP`
- `TD`
- `nuclei`
- `nucleoli`
- `cytoplasm`
- `artifacts`

Important display note:

- in normal annotator mode (`start_annotator.sh`), cytoplasm is still masked against nuclei in the viewer for editing convenience
- in processed review mode, that extra subtraction was explicitly disabled earlier because it visually broke masks

Processed review launcher exists:

- [/Users/nik/Downloads/Новая папка/start_processed_review.sh](/Users/nik/Downloads/Новая%20папка/start_processed_review.sh)

But unless there is a strong reason, prefer working from `by_image`.

## 7. Existing Script: `postprocess_annotations.py`

Script:

- [/Users/nik/Downloads/Новая папка/project/scripts/postprocess_annotations.py](/Users/nik/Downloads/Новая%20папка/project/scripts/postprocess_annotations.py)

Current role:

- experimental / helper postprocessing
- loads from `by_image`
- writes to `processed`
- can compute component-to-nucleus associations by center distance / overlap logic
- can export per-image association CSVs

Important caution:

This script went through many iterations during debugging. Some earlier versions:

- over-smoothed masks
- rescued nuclei from Cellpose
- changed cytoplasm labels in visually confusing ways
- created user distrust

The current version is much more conservative, but do not assume it is the final pipeline for publication.

If you continue from it, keep this principle:

- compute metadata and associations
- avoid changing user mask geometry

## 8. Backups That Exist

There are several backup folders because many operations were tested. The most important ones:

### Before subtraction

- [/Users/nik/Downloads/Новая папка/project/_backup_before_subtraction_20260330_171134](/Users/nik/Downloads/Новая%20папка/project/_backup_before_subtraction_20260330_171134)

### Deleted background backup

- [/Users/nik/Downloads/Новая папка/project/_backup_deleted_background_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_deleted_background_20260330)

### Deleted nucleoli / nuclei-fill history backup

- [/Users/nik/Downloads/Новая папка/project/_backup_deleted_nucleoli_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_deleted_nucleoli_20260330)

### Temporary backup for `01_001` cytoplasm restore attempt

- [/Users/nik/Downloads/Новая папка/project/_backup_restore_01001_cytoplasm_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_restore_01001_cytoplasm_20260330)

Do not delete these unless the user explicitly asks.

## 9. Important Historical Problems

Claude should know these, because repeating them will likely upset the user.

### Problem A: Background consumed too much time

Manual background annotation was explored, then removed. User decided:

- do not spend annotation effort on full background masks
- compute background algorithmically later

### Problem B: Processed review visually distorted cytoplasm

At one point:

- cytoplasm looked like a thin ring

The actual cause was:

- cytoplasm in processed review was being subtracted again in the viewer

This was fixed by changing `annotation_app.py` so extra subtraction does not happen in processed mode.

### Problem C: Nuclei masks for later images had holes

At one point nuclei from image index 17 onward had holes. Those holes were later intentionally filled in the editable `by_image` set because the user explicitly requested that.

### Problem D: `01_001` cytoplasm confusion

`01_001` had a very small `cytoplasm_point.tif` in `by_image`. There was also a larger Cellpose seed elsewhere.

This was a major source of confusion because it was unclear whether the small editable mask or the large seed represented the intended user annotation.

Current rule:

- trust the current `by_image` editable set unless the user explicitly asks to replace a file

## 10. What Is Stable Right Now

You can safely assume:

- the user’s current manual work is represented by `by_image`
- a snapshot of it exists
- subtraction has already been applied to the editable masks
- the user is currently satisfied with that subtraction step

The most recent confirmed-good state from the user was after this exact step:

- subtract `nucleoli` from `nuclei`
- subtract `nuclei` and `nucleoli` from `cytoplasm`

No further mask geometry edits should be done without explicit confirmation.

## 11. What Should Happen Next

The next meaningful milestone is **quantification**, not more annotation tooling.

Recommended next step:

1. Work from the snapshot or current `by_image`
2. Use current masks as final segmentation masks
3. Compute compartment intensities

Suggested rules for quantification:

- `nucleoli_final = nucleoli`
- `nucleus_final = nuclei`
  - note: nuclei already have nucleoli removed in current editable set after subtraction
- `cytoplasm_final = cytoplasm`
  - note: cytoplasm already has nuclei and nucleoli removed in current editable set after subtraction

Do not subtract again unless you explicitly verify the current files first.

### Background for quantification

The user no longer wants full background annotation.

Best approach:

- compute background algorithmically from intensity, not from manual masks
- likely use lower-percentile statistics on a computed candidate background

### Cytoplasm statistic

User preference evolved toward:

- using an upper percentile / top fraction of cytoplasmic intensity for measurement

This should happen during quantification, not in annotation.

### Associations

If needed for per-cell measurement:

- compute nucleus centroid
- compute connected components of nucleoli / cytoplasm
- assign them to the nearest/overlapping nucleus
- store this in a CSV, not by rewriting masks

## 12. What Not To Do

Do not:

- overwrite `by_image` casually
- expand or smooth masks unless user explicitly asks
- “rescue” masks from Cellpose seeds without permission
- trust `processed` more than `by_image`
- force cytoplasm labels to encode cell IDs if that changes how masks look
- spend more time on manual background segmentation

## 13. Suggested Safe Workflow for Claude

If continuing work:

1. Read this file first.
2. Treat `by_image` as the user-owned editable truth.
3. If you need to transform masks, make a new output folder or backup first.
4. For quantification:
   - use current masks
   - compute associations in CSV
   - compute fluorescence table
   - keep outputs separate from editable masks
5. If anything looks visually wrong, stop and inspect one concrete frame before running on all 30.

## 14. Quick Commands

Open current editable set:

```bash
cd "/Users/nik/Downloads/Новая папка"
zsh start_annotator.sh 1
```

Open saved snapshot folder:

```bash
open "/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843"
```

Open snapshot zip:

```bash
open "/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843.zip"
```

## 15. Final Plain-English Summary

The user spent a lot of time manually annotating these masks. The biggest priority now is:

- preserve that work
- avoid clever automatic “improvements”
- move toward quantification safely

If you continue this project, the best thing you can do is be conservative with masks and rigorous with measurement.
