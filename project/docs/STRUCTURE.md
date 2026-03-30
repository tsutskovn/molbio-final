# Project Structure

Main organized entrypoint:

- `/Users/nik/Downloads/Новая папка/project`

Folders:

- `raw/nd2`
  - original `.nd2` files
- `channels/gfp`
  - clean GFP images for Cellpose and viewing
- `channels/td`
  - TD channel images
- `cellpose/nuclei`
  - Cellpose nuclei outputs and masks
- `cellpose/cytoplasm`
  - Cellpose cytoplasm outputs made on clean GFP files
- `annotations/by_image`
  - per-image folders with TIFF channels and manual annotation layers
- `docs`
  - project notes
- `scripts`
  - helper scripts (reserved)

Current conventions:

- nuclei masks:
  - `...__nuclei_labels.tif`
- nucleoli masks:
  - `...__nucleoli_labels.tif`
- cytoplasm masks:
  - `...__cytoplasm_point.tif`
- background masks:
  - `...__background.tif`
- artifact masks:
  - `...__artifacts.tif`
