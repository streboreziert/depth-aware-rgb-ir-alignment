"""Reading the ToF depth map and closing its small holes."""

from __future__ import annotations

from pathlib import Path

import numpy as np

VERTEX = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("rgb", "u1", 3)])


def read_depth(path: str | Path) -> np.ndarray:
    """Read a depth image in millimetres from a binary PLY file.

    Pixels without a measurement are NaN. Two layouts are understood: one vertex for
    every pixel, and the range grid layout of the Point Cloud Library, which stores
    only the valid points plus a grid that says which pixel each point belongs to.
    """
    raw = Path(path).read_bytes()
    end = raw.index(b"end_header")
    body = raw.index(b"\n", end) + 1
    header = raw[:end].decode("ascii").split("\n")

    if "format binary_little_endian 1.0" not in header:
        raise ValueError(f"{path} is not a binary little endian PLY file")

    def number(prefix: str, default: int) -> int:
        return next((int(line.split()[-1]) for line in header if line.startswith(prefix)), default)

    width = number("obj_info num_cols", 640)
    height = number("obj_info num_rows", 480)
    count = number("element vertex", 0)
    points = np.frombuffer(raw, VERTEX, count, body)
    depth = np.full(width * height, np.nan)

    if number("element range_grid", 0):
        pixels = _range_grid_pixels(raw[body + points.nbytes :], width * height)
        filled = pixels >= 0
        depth[filled] = -points["z"][pixels[filled]]
    elif count == width * height:
        depth[:] = -points["z"]
    else:
        raise ValueError(f"{path} has {count} points for {width} by {height} pixels and no range grid")

    depth[depth == 0] = np.nan
    return depth.reshape(height, width)


def _range_grid_pixels(grid: bytes, size: int) -> np.ndarray:
    """Return the vertex index of every pixel, or -1 where the pixel has none.

    Each pixel is one byte, 0 or 1, followed by a 4 byte vertex index when it is 1.
    """
    index = np.full(size, -1, dtype=np.int64)
    position = 0
    for pixel in range(size):
        filled = grid[position]
        position += 1
        if filled:
            index[pixel] = int.from_bytes(grid[position : position + 4], "little")
            position += 4
    return index


def fill_small_holes(depth: np.ndarray, spatial_sigma: float = 1.0, depth_sigma: float = 0.05) -> np.ndarray:
    """Smooth the depth map without blurring edges, and fill single missing pixels.

    Works on 3 by 3 windows. Depths outside the 1st to 99th percentile count as
    missing. Where the whole window is empty the result is 0, meaning no depth.
    """
    low, high = np.nanpercentile(depth, [1, 99])
    depth = np.where((depth >= low) & (depth <= high), depth, np.nan)

    window = np.lib.stride_tricks.sliding_window_view(np.pad(depth, 1, mode="reflect"), (3, 3))
    window = window.reshape(*depth.shape, 9)
    known = np.isfinite(window)
    values = np.where(known, window, 0.0)

    neighbours = known.sum(axis=-1)
    mean = values.sum(axis=-1) / np.maximum(neighbours, 1)
    centre = np.where(np.isfinite(depth), depth, mean)

    offset = np.arange(3) - 1
    spatial = np.exp(-(offset[:, None] ** 2 + offset[None, :] ** 2) / (2 * spatial_sigma**2)).ravel()
    similar = np.exp(-((values - centre[..., None]) ** 2) / (2 * depth_sigma**2))
    weight = np.where(known, spatial * similar, 0.0)

    total = weight.sum(axis=-1)
    return np.where(total > 0, (values * weight).sum(axis=-1) / np.where(total > 0, total, 1), centre)
