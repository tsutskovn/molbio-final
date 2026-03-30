# Cellpose Quickstart

Open images from:

- `/Users/nik/Downloads/Новая папка/cellpose_gfp`

Use these settings first:

- `diameter = 22`
- `flow threshold = 0.5`
- `cellprob threshold = 0.8`
- `lower = 1.0`
- `upper = 99.0`
- `niter dynamics = 200`

Rules:

- if a mask touches the image border, delete it
- if Cellpose catches obvious junk, delete that mask
- save with `Cmd+S`
- go to next image with `D`

Relevant folders:

- GFP for Cellpose: `/Users/nik/Downloads/Новая папка/cellpose_gfp`
- TD for later review: `/Users/nik/Downloads/Новая папка/cellpose_td`
