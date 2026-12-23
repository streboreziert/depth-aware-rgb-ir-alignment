"""Plot how each homography element changes with depth, next to the fitted lines.

    python scripts/plot_calibration.py

Markers come from one chessboard distance each. Lines are the calibration that align.py uses.
"""

from __future__ import annotations

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from alignment.homography import load_calibration, load_corners
from common import DATA, RESULTS

DEPTHS = np.array([100, 150, 200, 250])
STYLE = {"ir": ("IR to ToF", "tab:orange", "o"), "rgb": ("RGB to ToF", "tab:blue", "s")}


def main() -> None:
    folder = DATA / "calibration" / "long_range"
    calibration = load_calibration(folder / "calibration.json")

    def corners(camera: str, depth: int) -> np.ndarray:
        return load_corners(folder / "corners" / f"{camera}_{depth}cm.txt")

    figure, axes = plt.subplots(3, 3, figsize=(11, 8), sharex=True, layout="constrained")
    line = np.linspace(DEPTHS[0], DEPTHS[-1], 50)
    for camera, (label, colour, marker) in STYLE.items():
        measured = np.array([cv2.findHomography(corners(camera, d), corners("tof", d))[0] for d in DEPTHS])
        fitted = calibration[camera].at(line)
        for (row, column), axis in np.ndenumerate(axes):
            axis.plot(DEPTHS, measured[:, row, column], marker, color=colour, label=f"{label}, measured")
            axis.plot(line, fitted[:, row, column], color=colour, linewidth=1, label=f"{label}, used")
            axis.set_title(f"H{row + 1}{column + 1}", fontsize=10)
            axis.grid(alpha=0.3)
    for axis in axes[-1]:
        axis.set_xlabel("Depth, cm")
    figure.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncols=4, frameon=False)

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / "calibration.png"
    figure.savefig(out, dpi=160)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
