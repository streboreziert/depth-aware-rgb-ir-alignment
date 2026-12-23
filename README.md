# depth-aware-rgb-ir-alignment

Lays an infrared image over an RGB image with the depth from a time of flight (ToF) camera.
Code and data for the IEEE ICNSC 2025 paper
[Depth-Aware RGB and IR Image Alignment Using ToF-Based Homography Interpolation](https://doi.org/10.1109/icnsc66229.2025.00078).

<p align="center">
  <img src="docs/kettle.jpg" alt="Photo of a kettle, its infrared image, and the heat drawn onto the photo" width="900">
</p>

## How it works

A single homography lines up two cameras at one distance only. Here each of its nine elements is a
straight line in depth, H(d) = A + B d, fitted to a chessboard at known distances. Every ToF pixel
then uses its own depth to find the infrared pixel and the RGB pixel that see the same point.

<p align="center">
  <img src="docs/pipeline.png" alt="Calibration of both cameras against the ToF camera, then alignment through the depth map" width="900">
</p>

## Quick start

Needs Python 3.10 or newer.

```sh
git clone https://github.com/streboreziert/depth-aware-rgb-ir-alignment
cd depth-aware-rgb-ir-alignment
pip install -e .
python scripts/align.py data/scenes/kettle --calibration close_range
```

The aligned images are saved in `results/kettle`. [data/README.md](data/README.md) lists the other scenes.

## Scripts

| Script | What it does |
|---|---|
| `align.py` | Aligns the infrared image of a scene to its RGB image |
| `find_corners.py` | Finds the chessboard corners in an image |
| `fit_calibration.py` | Fits H(d) from the corners |
| `plot_calibration.py` | Plots every element of H against depth |
| `overlay_corners.py` | Overlays the three views of one chessboard |
| `check_disc.py` | Measures how far a heated disc lands from its place in the RGB image |

They are in `scripts/`, and `--help` shows the options of each one.

## Your own cameras

1. Photograph a chessboard with 7 by 6 inner corners with all three cameras, at two or more distances.
2. Run `find_corners.py` on each image. Name the results like the files in `data/calibration/long_range/corners`.
   If it misses a board, `--tune` opens sliders for the grey levels.
3. Fit the calibration with
   `python scripts/fit_calibration.py --corners my_corners --ir-depths 100 250 --rgb-depths 100 250 --out my.json`.
   Use the same distances for both cameras. The errors of the two fits then mostly cancel out.
4. Put `depth.ply`, `ir.tif` and `rgb.tif` in one folder and run
   `python scripts/align.py my_scene --calibration my.json`.

## Tests

```sh
pip install -e ".[test]"
pytest
```

## Citation

```bibtex
@inproceedings{treize2025depth,
  author    = {Roberts Treize},
  title     = {Depth-Aware {RGB} and {IR} Image Alignment Using {ToF}-Based Homography Interpolation},
  booktitle = {2025 International Conference on Networking, Sensing and Control (ICNSC)},
  publisher = {IEEE},
  year      = {2025},
  doi       = {10.1109/icnsc66229.2025.00078}
}
```
