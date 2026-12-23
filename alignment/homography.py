"""Homographies that change with depth.

The RGB and infrared (IR) cameras are each tied to the ToF camera by a homography
whose nine elements are straight lines in depth:

    H(d) = intercept + slope * d

H maps camera pixels to ToF pixels and d is the depth in centimetres.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

CORNER_GRID = (7, 6)  # inner chessboard corners, columns by rows
CAMERAS = ("ir", "rgb")


@dataclass(frozen=True)
class LinearHomography:
    """Homography with elements linear in depth. Both arrays are 3 by 3."""

    intercept: np.ndarray
    slope: np.ndarray

    def at(self, depth_cm) -> np.ndarray:
        """Return H at one depth, or a stack of matrices for an array of depths."""
        depth = np.asarray(depth_cm, dtype=float)
        return self.intercept + self.slope * depth[..., None, None]


def load_corners(path: str | Path) -> np.ndarray:
    """Read corner positions from a text file with one "x, y" pair per line."""
    points = np.loadtxt(path, delimiter=",", comments="#", dtype=np.float32)
    expected = CORNER_GRID[0] * CORNER_GRID[1]
    if points.shape != (expected, 2):
        raise ValueError(f"{path} should hold {expected} corners, found {len(points)}")
    return points


def save_corners(path: str | Path, points: np.ndarray) -> None:
    np.savetxt(path, np.reshape(points, (-1, 2)), fmt="%.6f", delimiter=", ")


def fit(camera_corners: list[np.ndarray], tof_corners: list[np.ndarray], depths_cm: list[float]) -> LinearHomography:
    """Fit H(d) for one camera from the same chessboard seen at two or more depths."""
    if len(set(depths_cm)) < 2:
        raise ValueError("a depth dependent homography needs at least two different depths")
    matrices = [cv2.findHomography(cam, tof)[0] for cam, tof in zip(camera_corners, tof_corners, strict=True)]
    slope, intercept = np.polyfit(depths_cm, np.reshape(matrices, (-1, 9)), 1)
    return LinearHomography(intercept.reshape(3, 3), slope.reshape(3, 3))


def load_calibration(path: str | Path) -> dict[str, LinearHomography]:
    """Read the IR and RGB homographies from a calibration file."""
    data = json.loads(Path(path).read_text())
    return {
        camera: LinearHomography(np.array(data[camera]["intercept"], float), np.array(data[camera]["slope"], float))
        for camera in CAMERAS
    }


def save_calibration(path: str | Path, calibration: dict[str, LinearHomography]) -> None:
    def rows(matrix: np.ndarray) -> str:
        return "[" + ", ".join(json.dumps([float(f"{v:.8g}") for v in row]) for row in matrix) + "]"

    cameras = ",\n".join(
        f'  "{camera}": {{\n    "intercept": {rows(h.intercept)},\n    "slope": {rows(h.slope)}\n  }}'
        for camera, h in calibration.items()
    )
    Path(path).write_text("{\n" + cameras + "\n}\n")
