# PROJECT FULL HANDOFF

## Overview

This project is a microscopy segmentation and quantification workflow built around paired images for each field of view.

For each image ID there are two channels:

- `GFP` — fluorescence-related signal, used visually for nucleus / nucleoli and later for intensity quantification
- `TD` — structural / boundary-related signal, used visually for cytoplasm and general cell structure

The main biological compartments are:

1. `nucleus`
2. `nucleoli`
3. `cytoplasm`
4. `background`

Current strategic decision:

- the user has finished manual annotation for the main working dataset
- manual background annotation is no longer considered a priority
- the most important asset now is preserving the user’s masks safely
- the next useful stage is either:
  - training segmentation models
  - or building the quantification pipeline

The user explicitly asked for this handoff so another model/agent (Claude) can continue safely.

## Core Principle

The single most important rule is:

- **do not casually overwrite the user’s editable masks**

The project went through several rounds of experimental postprocessing, and that created confusion and user frustration. Because of that, the continuation of work must be conservative and traceable.

## Source of Truth

The user’s editable, manually corrected masks are in:

- [/Users/nik/Downloads/Новая папка/project/annotations/by_image](/Users/nik/Downloads/Новая%20папка/project/annotations/by_image)

This directory must be treated as the working source of truth.

Each image folder typically contains:

- `__00_GFP.tif`
- `__01_TD.tif`
- `__nuclei_labels.tif`
- `__nucleoli_labels.tif`
- `__cytoplasm_point.tif`
- `__artifacts.tif`
- optional additional helper files such as previews or old Cellpose artifacts

Important:

- `cytoplasm_point.tif` is a historical name
- it currently stores the full cytoplasm mask, not a single point

## Snapshot of Current Annotation State

A frozen snapshot of the current annotation set exists:

- folder: [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843)
- zip: [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843.zip](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843.zip)
- manifest: [/Users/nik/Downloads/Новая папка/annotation_snapshot_20260330_165843/manifest.csv](/Users/nik/Downloads/Новая%20папка/annotation_snapshot_20260330_165843/manifest.csv)

This snapshot was created from `by_image`, not from processed outputs.

Snapshot facts:

- `30` image IDs
- `180` files total
- for each image there are `6` main files:
  - `GFP`
  - `TD`
  - `nuclei_labels`
  - `nucleoli_labels`
  - `cytoplasm_point`
  - `artifacts`

This snapshot is a safe checkpoint for future work.

## Dataset IDs

The pilot / current working list is in:

- [/Users/nik/Downloads/Новая папка/annotation_id_list.txt](/Users/nik/Downloads/Новая%20папка/annotation_id_list.txt)

It contains 30 fields:

- `01_001` … `01_008`
- `04_001` … `04_008`
- `07_001` … `07_007`
- `08_001` … `08_007`

## Current Mask State

At the latest accepted step, subtraction was applied directly to the editable `by_image` masks:

- from `nuclei`, subtract `nucleoli`
- from `cytoplasm`, subtract `nuclei`
- from `cytoplasm`, subtract `nucleoli`

This was applied per image folder only, so masks from one image were never mixed with another image.

Backup before subtraction:

- [/Users/nik/Downloads/Новая папка/project/_backup_before_subtraction_20260330_171134](/Users/nik/Downloads/Новая%20папка/project/_backup_before_subtraction_20260330_171134)
- manifest: [/Users/nik/Downloads/Новая папка/project/_backup_before_subtraction_20260330_171134/manifest.csv](/Users/nik/Downloads/Новая%20папка/project/_backup_before_subtraction_20260330_171134/manifest.csv)

This means the current editable masks in `by_image` are already closer to final measurement masks than the backup set.

## What the User Wanted and Did Not Want

### User wants

- preserve manual annotations
- avoid further accidental damage
- use the current dataset for future modeling
- eventually train models
- eventually compute fluorescence tables

### User does not want

- aggressive automatic geometry edits
- invisible or surprising postprocessing
- pretty-looking but biologically altered masks
- background annotation work if it does not help the model

The user had a strong negative reaction when mask geometry was changed unexpectedly. This matters operationally: future work should be transparent and conservative.

## Important History of What Happened

The project already went through many iterations. This section is here so Claude does not repeat the same mistakes.

### 1. Manual background became a dead end

Several versions of automatic/manual background were explored:

- border-based background
- Otsu-based dark outside regions
- darkest islands on GFP

Eventually the user decided:

- do not continue manual background annotation
- background should be computed algorithmically later during quantification

The background layer was removed from the main annotator workflow.

### 2. Processed masks caused confusion

At several points, `processed` masks diverged from `by_image` too much and became visually misleading.

Examples of problems:

- cytoplasm became a thin ring because of repeated subtraction
- nuclei were “rescued” from Cellpose seeds and ended up replacing user masks
- component IDs were remapped in ways that visually made masks look merged or wrong

Because of this, the user lost trust in processed outputs for manual review.

### 3. `01_001` cytoplasm mismatch

For `01_001`, there was a mismatch between:

- the editable `by_image` cytoplasm mask
- a much larger Cellpose seed mask

This created confusion because the editable file looked very small at one point.

At the end of the interaction, the working principle was restored:

- trust the current editable set
- do not silently replace editable masks from Cellpose unless explicitly requested

### 4. Nuclei holes in later images

Images from index 17 onward (`07_*`, `08_*`) had holes in nuclei masks.

The user explicitly requested those holes be filled in the editable `by_image` dataset.

That fix was applied directly to `nuclei_labels` in `by_image` starting from image index 17.

Backup of the pre-fill state exists:

- [/Users/nik/Downloads/Новая папка/project/_backup_fill_nuclei_holes_from_17_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_fill_nuclei_holes_from_17_20260330)

### 5. Deleting and restoring background and nucleoli

There are several backup folders because background and nucleoli layers were repeatedly created/deleted/restored during experimentation.

Important backups:

- [/Users/nik/Downloads/Новая папка/project/_backup_deleted_background_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_deleted_background_20260330)
- [/Users/nik/Downloads/Новая папка/project/_backup_deleted_nucleoli_20260330](/Users/nik/Downloads/Новая%20папка/project/_backup_deleted_nucleoli_20260330)

Do not delete these unless explicitly requested.

## Current Tooling

### Main annotator

- code: [/Users/nik/Downloads/Новая папка/annotation_app.py](/Users/nik/Downloads/Новая%20папка/annotation_app.py)
- launcher: [/Users/nik/Downloads/Новая папка/start_annotator.sh](/Users/nik/Downloads/Новая%20папка/start_annotator.sh)

Launch:

```bash
cd "/Users/nik/Downloads/Новая папка"
zsh start_annotator.sh 1
```

It loads from:

- editable images and masks in `by_image`

Important current behavior:

- in normal mode, cytoplasm is displayed with nuclei removed in the viewer for convenience
- the saved editable files are still the ones in `by_image`

### Processed review

There is also:

- [/Users/nik/Downloads/Новая папка/start_processed_review.sh](/Users/nik/Downloads/Новая%20папка/start_processed_review.sh)

This opens the `processed` outputs, not the editable truth set.

Unless there is a specific reason, do not use processed review as the main reference for user-facing annotation work.

### Helper scripts

Scripts in:

- [/Users/nik/Downloads/Новая папка/project/scripts](/Users/nik/Downloads/Новая%20папка/project/scripts)

Current files:

- [/Users/nik/Downloads/Новая папка/project/scripts/autofill_missing_annotations.py](/Users/nik/Downloads/Новая%20папка/project/scripts/autofill_missing_annotations.py)
- [/Users/nik/Downloads/Новая папка/project/scripts/postprocess_annotations.py](/Users/nik/Downloads/Новая%20папка/project/scripts/postprocess_annotations.py)

### `autofill_missing_annotations.py`

This script was used during the exploratory phase to create missing annotations automatically. It should not be considered trusted final production logic.

Main caution:

- it was helpful for experimentation
- it is not the right source of truth for future scientific analysis

### `postprocess_annotations.py`

This script became the main experimental postprocessing script and currently includes:

- loading current masks
- optional fallback loading from Cellpose seeds
- component-to-nucleus association by overlap / dilation / centroid distance
- generation of processed masks
- association CSV export
- background helper logic

Its current state is useful as reference, but it has historical baggage from many experiments.

If Claude continues, it may be better to:

- either simplify it into a clean “quantification prep” script
- or write a new script from scratch that only does the final desired operations

## Current Safe Understanding of Processed Outputs

`processed` is an output workspace, not the editable truth set.

Typical contents per image:

- `__nuclei_corrected.tif`
- `__nucleoli_labels.tif`
- `__cytoplasm_corrected.tif`
- `__artifacts.tif`
- `__background.tif`
- `__overlay.png`
- `__associations.csv`

These are useful for:

- debugging
- review
- future quantification staging

But they should not replace the original masks in `by_image`.

## What Is Already Confirmed Good

The user explicitly confirmed one key operation as correct:

- subtract `nucleoli` from `nuclei`
- subtract `nuclei` and `nucleoli` from `cytoplasm`

This is the most recent accepted manipulation on the actual working mask set.

So if future quantification uses `by_image` directly, the logic should be aware that:

- current `nuclei_labels` may already represent `nucleus minus nucleoli`
- current `cytoplasm_point` may already represent `cytoplasm minus nuclei minus nucleoli`

Claude should verify this before subtracting again, to avoid double subtraction.

## What To Do Next

There are two plausible next tracks:

### Track A: Train segmentation models now

This is what the user said they want to do next.

Recommended approach:

1. Use the current manually annotated `by_image` set as training labels.
2. Prepare a training dataset in a separate folder.
3. Do not train directly from `processed`.
4. Start with segmentation tasks, not quantification.

Suggested decomposition:

- model for `nucleus`
- model for `nucleoli`
- model for `cytoplasm`

Or at least:

- one multi-head / multi-class setup with careful validation

Input channels:

- use both `GFP` and `TD`

Why:

- `GFP` helps for nucleus / nucleoli
- `TD` helps for cytoplasm / structure

Recommended first model family:

- U-Net style model
- likely via `segmentation_models_pytorch` or a plain PyTorch implementation

Why not jump straight into a huge model:

- dataset is still only 30 annotated fields
- a clean training pipeline matters more right now than architecture hype

### Track B: Build quantification pipeline first

This was discussed several times earlier.

Suggested quantification design:

- use current masks
- compute background algorithmically
- for cytoplasm use upper-percentile / top fraction statistic inside cytoplasm
- for background use lower-percentile statistic algorithmically

However, the user currently prefers to start with model training first.

## Recommended Training Dataset Preparation

Best next action for Claude:

Create a clean training dataset folder, separate from raw annotations.

Example suggested structure:

- `project/training_dataset/`
- `project/training_dataset/images/`
- `project/training_dataset/masks_nuclei/`
- `project/training_dataset/masks_nucleoli/`
- `project/training_dataset/masks_cytoplasm/`
- `project/training_dataset/splits/train.txt`
- `project/training_dataset/splits/val.txt`
- `project/training_dataset/splits/test.txt`
- `project/training_dataset/metadata.csv`

Use the current 30 image IDs from `annotation_id_list.txt`.

Suggested split:

- train: 21
- val: 4 or 5
- test: 4 or 5

Stratify by series if possible:

- some from `01`
- some from `04`
- some from `07`
- some from `08`

## Important Modeling Notes

### Should background be a trained class?

Most likely no.

Reason:

- background manual annotation was not useful
- user decided background should be algorithmic
- training effort should focus on biologically meaningful compartments

Therefore, for training:

- `nucleus`
- `nucleoli`
- `cytoplasm`

are the main targets.

### Are percentiles part of training labels?

No.

Percentiles should be part of the later quantification stage, not part of segmentation training.

The model should learn full compartment masks, not “top quartile cytoplasm” or “darkest background”.

## What Not To Do Next

Do not:

- overwrite `by_image` again without a fresh backup
- try to beautify the masks
- reintroduce manual background labeling as the core workflow
- let `processed` silently become the new truth set
- mix image files across folders
- apply subtraction multiple times without checking current mask semantics

## Safe Continuation Checklist

If Claude continues from here, the safest order is:

1. Read this file and the earlier handoff.
2. Treat `by_image` as the current working truth.
3. Make a fresh backup before any new transformation.
4. Prepare a separate training dataset folder.
5. Train the first segmentation baseline from that dataset.
6. Only after that, build the fluorescence quantification table.

## Earlier Handoff

There is also an earlier handoff file:

- [/Users/nik/Downloads/Новая папка/project/docs/HANDOFF_FOR_CLAUDE.md](/Users/nik/Downloads/Новая%20папка/project/docs/HANDOFF_FOR_CLAUDE.md)

This new file should be treated as the more complete and more up-to-date version, especially for:

- current editable truth location
- subtraction state
- snapshot location
- user trust / safety constraints

## Final Practical Summary

If another agent starts cold, the shortest correct mental model is:

- the user spent a lot of time making masks
- editable masks are in `by_image`
- a safe snapshot exists
- background is no longer a manual target
- current masks have already gone through accepted subtraction
- the next sensible task is building a training dataset and training segmentation models

Be conservative with the user’s masks. Move fast on training and quantification, not on mask “improvements”.
