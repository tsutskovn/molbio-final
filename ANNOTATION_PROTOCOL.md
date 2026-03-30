# Annotation Protocol

Data:

- Raw ND2 files: `2026.03.27_E-NLS etc`
- Exported TIFF files: `annotation_exports`

For each field there are two channels:

- `__00_GFP.tif` -> use for nucleus / nucleoli signal and fluorescence measurement
- `__01_TD.tif` -> use for cell and cytoplasm boundaries

Recommended pilot images:

- `01_001`
- `01_002`
- `01_003`
- `01_004`
- `01_005`
- `04_001`
- `04_002`
- `04_003`
- `07_001`
- `08_001`

Workflow:

1. Open `Cellpose GUI`.
2. Load `annotation_exports/<image_id>/<image_id>__00_GFP.tif`.
3. Use the nuclei model to get draft nucleus masks.
4. Save the result in the same folder.
5. Open `napari`.
6. Load both TIFF channels for the same image:
   - `__00_GFP.tif`
   - `__01_TD.tif`
7. Load the draft mask from Cellpose.
8. Correct nucleus masks.
9. Add manual label layers for:
    - `nucleoli`
    - `cytoplasm_point`
    - `background`
    - `artifacts`

Priority:

1. `nuclei` from Cellpose, corrected if needed
2. `nucleoli` drawn manually
3. `background`
4. `artifacts`
5. `cytoplasm_point` when usable

Rules:

- If several nucleoli are visible, label all of them.
- Draw nucleoli manually in `napari` on the `GFP` channel.
- One nucleolus = one separate labeled region.
- Keep nucleoli separate; do not merge nearby nucleoli into one blob.
- Draw nucleoli only inside the corresponding nucleus.
- If a candidate nucleolus is very uncertain, leave it out instead of labeling obvious noise.
- For each usable cell, place one `cytoplasm_point`: one small mark on the brightest reasonably homogeneous cytoplasmic location for that cell.
- `cytoplasm_point` should avoid the nucleus, nucleoli, obvious organelles/clumps, borders, and visible artifacts.
- Do not outline the whole cytoplasm.
- If a reliable cytoplasmic location cannot be chosen, leave `cytoplasm_point` empty for that cell.
- If a dark/bright spot looks like a defect, dust, or artifact, put it in `artifacts`.
- Mark background in several clean black regions, not in one single point.
- If a cell or nucleus touches the image border, exclude it from annotation/measurement.

What to trust by channel:

- `GFP`: nucleus / nucleoli / fluorescence
- `TD`: choose and verify the cytoplasmic ROI location
