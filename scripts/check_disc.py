"""Check the alignment on a heated red disc.

    python scripts/check_disc.py data/scenes/disc_150cm

Finds the disc in the RGB image and its hot spot in the infrared image, sends the hot
spot through the alignment and prints how far from the disc it lands.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

from alignment.depth import fill_small_holes, read_depth
from alignment.homography import load_calibration
from alignment.targets import find_circles, find_hot_spot
from alignment.warp import load_ir, load_rgb, map_pixels
from common import calibration_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("scene", type=Path, help="folder with depth.ply, ir.tif and rgb.tif")
    parser.add_argument(
        "--calibration",
        type=calibration_file,
        default="long_range",
        help="long_range, close_range or the path of a calibration file",
    )
    args = parser.parse_args()

    calibration = load_calibration(args.calibration)
    depth = fill_small_holes(read_depth(args.scene / "depth.ply"))
    ir, rgb = load_ir(args.scene / "ir.tif"), load_rgb(args.scene / "rgb.tif")

    circles = find_circles(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    if not circles:
        parser.exit(1, "No disc found in the RGB image\n")
    disc, spot = circles[0], find_hot_spot(ir)

    pixels = map_pixels(depth, calibration, ir.shape[1::-1], rgb.shape[1::-1])
    near = (np.hypot(*(pixels.ir - [spot.x, spot.y]).transpose(2, 0, 1)) < 2) & (depth > 0)
    x, y = np.median(pixels.rgb[near], axis=0)

    print(f"Disc in the RGB image      {disc.x:.0f}, {disc.y:.0f}  radius {disc.radius:.0f}")
    print(f"Hot spot in the IR image   {spot.x:.0f}, {spot.y:.0f}  radius {spot.radius:.0f}")
    print(f"Hot spot after alignment   {x:.0f}, {y:.0f}")
    print(f"Distance to the disc       {np.hypot(x - disc.x, y - disc.y):.1f} RGB pixels")


if __name__ == "__main__":
    main()
