"""Fit the depth dependent homographies from the saved chessboard corners.

    python scripts/fit_calibration.py --out calibration.json

The default depths give the numbers in data/calibration/long_range/calibration.json.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from alignment.homography import fit, load_corners, save_calibration
from common import DATA


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--corners", type=Path, default=DATA / "calibration" / "long_range" / "corners")
    parser.add_argument("--ir-depths", type=int, nargs="+", default=[100, 250], metavar="CM")
    parser.add_argument("--rgb-depths", type=int, nargs="+", default=[150, 250], metavar="CM")
    parser.add_argument("--out", type=Path, help="where to save the calibration")
    args = parser.parse_args()

    def corners(camera: str, depths: list[int]) -> list[np.ndarray]:
        return [load_corners(args.corners / f"{camera}_{depth}cm.txt") for depth in depths]

    calibration = {
        camera: fit(corners(camera, depths), corners("tof", depths), depths)
        for camera, depths in (("ir", args.ir_depths), ("rgb", args.rgb_depths))
    }
    for camera, homography in calibration.items():
        print(f"{camera} to ToF, d in cm")
        for (row, column), a in np.ndenumerate(homography.intercept):
            print(f"  H{row + 1}{column + 1}(d) = {a:.6g} {homography.slope[row, column]:+.6g} d")
    if args.out:
        save_calibration(args.out, calibration)
        print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
