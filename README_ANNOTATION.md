# Annotation Tools

The annotation environment is installed in:

- `.venv-microscopy`

Launch tools from this folder:

- `./start_napari.command`
- `./start_cellpose.command`

Or from Terminal:

```bash
cd "/Users/nik/Downloads/Новая папка"
./start_napari.command
./start_cellpose.command
```

What to use:

- `Cellpose GUI` for automatic draft masks
- `napari` for final correction and manual annotation

Recommended workflow:

1. Open the boundary/structure image in `Cellpose GUI`.
2. Run automatic segmentation to get draft nucleus masks.
3. Save the draft masks.
4. Open both image channels and the draft mask in `napari`.
5. Correct nuclei and add `nucleoli`, `cytoplasm_point`, `background`, and `artifacts`.
