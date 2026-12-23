"""Align the infrared image of a scene to its RGB image, using the ToF depth of every pixel.

    python scripts/align.py data/scenes/kettle --calibration close_range

A scene folder holds depth.ply, ir.tif and rgb.tif. Results go to results/<scene>.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from alignment.depth import fill_small_holes, read_depth
from alignment.homography import load_calibration
from alignment.warp import heat_overlay, load_ir, load_rgb, map_pixels, warp_ir_to_rgb
from common import RESULTS, calibration_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("scene", type=Path, help="folder with depth.ply, ir.tif and rgb.tif")
    parser.add_argument(
        "--calibration",
        type=calibration_file,
        default="long_range",
        help="long_range, close_range or the path of a calibration file",
    )
    parser.add_argument("--threshold", type=int, default=35, help="IR value above which the overlay shows heat")
    parser.add_argument("--out", type=Path, help="folder for the results")
    args = parser.parse_args()

    calibration = load_calibration(args.calibration)
    depth = fill_small_holes(read_depth(args.scene / "depth.ply"))
    ir, rgb = load_ir(args.scene / "ir.tif"), load_rgb(args.scene / "rgb.tif")

    pixels = map_pixels(depth, calibration, ir.shape[1::-1], rgb.shape[1::-1])
    warped = warp_ir_to_rgb(ir, pixels, rgb.shape)
    overlay = heat_overlay(rgb, warped, args.threshold)

    out = args.out or RESULTS / args.scene.resolve().name
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(warped).save(out / "ir_on_rgb.png")
    Image.fromarray(np.hstack([np.repeat(warped[..., None], 3, axis=-1), rgb])).save(out / "side_by_side.png")
    Image.fromarray(overlay).save(out / "heat_overlay.png")
    print(f"Saved ir_on_rgb.png, side_by_side.png and heat_overlay.png in {out}")


if __name__ == "__main__":
    main()
