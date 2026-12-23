"""Moving infrared pixels onto the RGB image, one ToF pixel at a time."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from matplotlib import colormaps
from PIL import Image
from scipy.ndimage import distance_transform_edt

from .homography import LinearHomography


@dataclass(frozen=True)
class PixelMap:
    """For every ToF pixel, the IR and RGB pixel that see the same point.

    Both arrays have shape (height, width, 2) and hold x, y.
    """

    ir: np.ndarray
    rgb: np.ndarray


def load_rgb(path: str | Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def load_ir(path: str | Path) -> np.ndarray:
    """Read an infrared image as 8 bit grey. 16 bit images are stretched to the full range."""
    image = np.array(Image.open(path))
    if image.ndim == 3:
        return cv2.cvtColor(image[..., :3], cv2.COLOR_RGB2GRAY)
    if image.dtype == np.uint8:
        return image
    low, high = image.min(), image.max()
    return ((image.astype(float) - low) / max(high - low, 1) * 255).astype(np.uint8)


def map_pixels(
    depth: np.ndarray,
    calibration: dict[str, LinearHomography],
    ir_size: tuple[int, int],
    rgb_size: tuple[int, int],
) -> PixelMap:
    """Find the IR and RGB pixel behind every ToF pixel.

    depth is in millimetres with 0 for no depth. Sizes are width by height. ToF pixels
    are counted from 1, as in the original code. Points that fall outside an image are
    moved to its nearest edge.
    """
    height, width = depth.shape
    columns, rows = np.meshgrid(np.arange(1, width + 1), np.arange(1, height + 1))
    tof = np.stack([columns, rows, np.ones_like(rows)], axis=-1).astype(float)

    def project(homography: LinearHomography, size: tuple[int, int]) -> np.ndarray:
        tof_to_camera = np.linalg.inv(homography.at(depth / 10))
        point = np.einsum("...ij,...j->...i", tof_to_camera, tof)
        pixel = np.round(point[..., :2] / point[..., 2:])
        return np.clip(pixel, 0, np.array(size) - 1).astype(int)

    return PixelMap(ir=project(calibration["ir"], ir_size), rgb=project(calibration["rgb"], rgb_size))


def warp_ir_to_rgb(ir: np.ndarray, pixels: PixelMap, rgb_shape: tuple[int, ...]) -> np.ndarray:
    """Return the IR image as the RGB camera would see it. Gaps take the nearest known value."""
    warped = np.zeros(rgb_shape[:2], dtype=ir.dtype)
    known = np.zeros(rgb_shape[:2], dtype=bool)
    x, y = pixels.rgb.reshape(-1, 2).T
    warped[y, x] = ir[pixels.ir[..., 1], pixels.ir[..., 0]].ravel()
    known[y, x] = True

    nearest = distance_transform_edt(~known, return_distances=False, return_indices=True)
    return warped[tuple(nearest)]


def heat_overlay(rgb: np.ndarray, warped_ir: np.ndarray, threshold: int = 35, opacity: float = 0.6) -> np.ndarray:
    """Colour the warm areas of an aligned IR image over a grey copy of the RGB image."""
    grey = np.repeat(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)[..., None], 3, axis=-1)
    colour = colormaps["jet"](warped_ir)[..., :3] * 255
    warm = warped_ir > threshold
    overlay = grey.copy()
    overlay[warm] = (opacity * colour[warm] + (1 - opacity) * grey[warm]).astype(np.uint8)
    return overlay
