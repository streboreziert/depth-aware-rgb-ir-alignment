"""Overlay the three views of one chessboard to check the corners by eye.

    python scripts/overlay_corners.py 150

RGB is red, IR is green and ToF is blue, all in the ToF frame. Where the views agree the
board turns grey and the dots of the three cameras sit on top of each other.
"""

from __future__ import annotations

import argparse

import cv2
import numpy as np

from alignment.homography import load_corners
from common import DATA, RESULTS

CHANNEL = {"tof": 0, "ir": 1, "rgb": 2}  # position in OpenCV's blue, green, red order


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("depth", type=int, choices=(100, 150, 200, 250), help="chessboard distance in cm")
    depth = parser.parse_args().depth

    folder = DATA / "calibration" / "long_range"
    corners = {camera: load_corners(folder / "corners" / f"{camera}_{depth}cm.txt") for camera in CHANNEL}
    images = {
        camera: cv2.imread(str(next((folder / "images").glob(f"{camera}_{depth}cm.tif*"))), cv2.IMREAD_GRAYSCALE)
        for camera in CHANNEL
    }
    height, width = images["tof"].shape
    overlay = np.zeros((height, width, 3), np.uint8)
    dots = []

    for camera, channel in CHANNEL.items():
        to_tof, _ = cv2.findHomography(corners[camera], corners["tof"])
        view = cv2.warpPerspective(images[camera], to_tof, (width, height))
        overlay[..., channel] = cv2.normalize(view, None, 0, 255, cv2.NORM_MINMAX)
        moved = cv2.perspectiveTransform(corners[camera].reshape(-1, 1, 2), to_tof).reshape(-1, 2)
        error = np.sqrt(((moved - corners["tof"]) ** 2).sum(axis=1).mean())
        print(f"{camera:4} corners land within {error:.2f} ToF pixels")
        dots.append((moved, tuple(255 if c == channel else 0 for c in range(3))))

    for points, colour in dots:
        for x, y in points.astype(int):
            cv2.circle(overlay, (int(x), int(y)), 2, colour, -1)

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"corners_{depth}cm.png"
    cv2.imwrite(str(out), overlay)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
