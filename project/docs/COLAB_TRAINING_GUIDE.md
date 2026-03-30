# Colab Training Guide

## Goal

Train the first segmentation baseline in Google Colab using the current manually annotated dataset.

Targets:

1. `nuclei`
2. `nucleoli`
3. `cytoplasm`

Inputs:

- `GFP`
- `TD`

Stored as a 2-channel normalized image tensor.

## Dataset Location

After running the preparation script, the training dataset will be here:

- [/Users/nik/Downloads/Новая папка/project/training_dataset_v1](/Users/nik/Downloads/Новая%20папка/project/training_dataset_v1)

## Preparation Script

Script:

- [/Users/nik/Downloads/Новая папка/project/scripts/prepare_training_dataset.py](/Users/nik/Downloads/Новая%20папка/project/scripts/prepare_training_dataset.py)

Run locally:

```bash
cd "/Users/nik/Downloads/Новая папка"
.venv-microscopy/bin/python project/scripts/prepare_training_dataset.py
```

This creates:

- `images/*.npy`
- `masks/nuclei/*.tif`
- `masks/nucleoli/*.tif`
- `masks/cytoplasm/*.tif`
- `masks/artifacts/*.tif`
- `metadata.csv`
- `splits/train.txt`
- `splits/val.txt`
- `splits/test.txt`

## Training Script for Colab

Script:

- [/Users/nik/Downloads/Новая папка/project/training/train_multitask_colab.py](/Users/nik/Downloads/Новая%20папка/project/training/train_multitask_colab.py)

This is a first baseline:

- 2-channel input
- 3 output heads packed into one output tensor
- predicts:
  - nuclei
  - nucleoli
  - cytoplasm

Loss:

- `BCEWithLogitsLoss`
- plus Dice loss

## Suggested Colab Steps

### 1. Upload or mount data

Simplest options:

- upload `project/training_dataset_v1`
- or mount Google Drive and copy this folder there

### 2. Install requirements in Colab

```python
!pip install tifffile
```

PyTorch is usually already available in Colab.

### 3. Run training

Example:

```bash
python train_multitask_colab.py \
  --dataset-root /content/training_dataset_v1 \
  --output-dir /content/outputs \
  --epochs 50 \
  --batch-size 4 \
  --lr 1e-3
```

## Notes

- This is a **baseline**, not the final model.
- Do not treat this as the final publication-quality training setup yet.
- The purpose is to get a reliable first model and inspect failure modes.

## Recommended Next Improvements After Baseline

1. Add augmentations.
2. Add per-class validation metrics.
3. Save prediction previews per epoch.
4. Compare:
   - one 3-head model
   - vs separate models per compartment
5. Later consider a stronger U-Net backbone or `segmentation_models_pytorch`.
