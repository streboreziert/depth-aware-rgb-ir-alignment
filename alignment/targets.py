"""Finding the calibration and verification targets in an image."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .homography import CORNER_GRID


@dataclass(frozen=True)
class Circle:
    x: float
    y: float
    radius: float


def find_chessboard(grey: np.ndarray) -> np.ndarray | None:
    """Return the inner chessboard corners row by row from the top left, or None.

    Tries both of OpenCV's chessboard searches on the image itself, on a copy twice the
    size and on a copy with more local contrast. Small infrared images need the copies.
    """
    enlarged = cv2.resize(grey, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    contrast = cv2.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(grey)
    for image, scale in ((grey, 1), (enlarged, 2), (contrast, 1)):
        found, corners = cv2.findChessboardCorners(image, CORNER_GRID)
        if not found:
            found, corners = cv2.findChessboardCornersSB(image, CORNER_GRID, flags=cv2.CALIB_CB_EXHAUSTIVE)
        if found:
            corners = (corners.reshape(-1, 2) + 0.5) / scale - 0.5
            return corners if corners[0].sum() < corners[-1].sum() else corners[::-1]
    return None


def three_levels(grey: np.ndarray, lower: int, upper: int) -> np.ndarray:
    """Reduce an image to black, grey and white. Helps with low contrast infrared chessboards."""
    levels = np.zeros_like(grey)
    levels[(grey >= lower) & (grey <= upper)] = 127
    levels[grey > upper] = 255
    return levels


def find_circles(grey: np.ndarray, min_radius: int = 10, max_radius: int = 100) -> list[Circle]:
    """Find circles with the Hough transform, strongest first."""
    circles = cv2.HoughCircles(
        cv2.GaussianBlur(grey, (9, 9), 2),
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=50,
        param1=50,
        param2=30,
        minRadius=min_radius,
        maxRadius=max_radius,
    )
    if circles is None:
        return []
    return [Circle(*(float(round(v)) for v in circle[:3])) for circle in circles.reshape(-1, circles.shape[-1])]


def find_hot_spot(ir: np.ndarray, min_fill: float = 0.5) -> Circle:
    """Return the centre and mean radius of the largest compact warm area in an 8 bit IR image.

    Compact means that the area fills at least min_fill of its enclosing circle. This skips
    the hot stripe that the infrared sensor leaves across the whole image.
    """
    _, warm = cv2.threshold(cv2.GaussianBlur(ir, (5, 5), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    outlines, _ = cv2.findContours(warm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    def fill(outline: np.ndarray) -> float:
        _, radius = cv2.minEnclosingCircle(outline)
        return cv2.contourArea(outline) / (np.pi * radius**2)

    compact = [outline for outline in outlines if fill(outline) >= min_fill]
    if not compact:
        raise ValueError("no compact warm area found")
    outline = max(compact, key=cv2.contourArea)
    moments = cv2.moments(outline)
    x, y = moments["m10"] / moments["m00"], moments["m01"] / moments["m00"]
    radius = np.hypot(outline[..., 0] - x, outline[..., 1] - y).mean()
    return Circle(x, y, float(radius))
