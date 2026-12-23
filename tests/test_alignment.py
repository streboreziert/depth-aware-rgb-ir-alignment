from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

from alignment.depth import VERTEX, fill_small_holes, read_depth
from alignment.homography import LinearHomography, fit, load_calibration, load_corners, save_calibration
from alignment.targets import find_chessboard, find_hot_spot
from alignment.warp import heat_overlay, load_ir, load_rgb, map_pixels, warp_ir_to_rgb

DATA = Path(__file__).resolve().parent.parent / "data"
CALIBRATION = DATA / "calibration"
SCENES = DATA / "scenes"


def write_ply(path: Path, depth: np.ndarray, range_grid: bool) -> None:
    """Write a small depth image in one of the two layouts that read_depth understands."""
    height, width = depth.shape
    flat = depth.ravel()
    valid = np.isfinite(flat)
    points = np.zeros(valid.sum() if range_grid else flat.size, VERTEX)
    points["z"] = -flat[valid] if range_grid else -flat
    header = [
        "ply",
        "format binary_little_endian 1.0",
        f"obj_info num_cols {width}",
        f"obj_info num_rows {height}",
        f"element vertex {len(points)}",
    ]
    grid = b""
    if range_grid:
        header.append(f"element range_grid {flat.size}")
        numbers = iter(range(len(points)))
        grid = b"".join(b"\x01" + next(numbers).to_bytes(4, "little") if v else b"\x00" for v in valid)
    path.write_bytes("\n".join([*header, "end_header\n"]).encode() + points.tobytes() + grid)


@pytest.mark.parametrize("range_grid", [True, False])
def test_read_depth_puts_every_point_on_its_pixel(tmp_path, range_grid):
    depth = np.arange(1, 13, dtype=float).reshape(3, 4) * 100
    depth[0, 1] = depth[2, 3] = np.nan
    write_ply(tmp_path / "depth.ply", depth, range_grid)
    np.testing.assert_array_equal(read_depth(tmp_path / "depth.ply"), depth)


def test_single_missing_pixel_takes_the_depth_around_it():
    depth = np.full((9, 9), 1500.0)
    depth[4, 4] = np.nan
    np.testing.assert_allclose(fill_small_holes(depth), 1500.0)


@pytest.mark.parametrize(("camera", "depths"), [("ir", [100, 250]), ("rgb", [150, 250])])
def test_fit_gives_the_numbers_in_the_calibration_file(camera, depths):
    corners = {
        name: [load_corners(CALIBRATION / "long_range" / "corners" / f"{name}_{d}cm.txt") for d in depths]
        for name in (camera, "tof")
    }
    fitted = fit(corners[camera], corners["tof"], depths)
    stored = load_calibration(CALIBRATION / "long_range" / "calibration.json")[camera]
    for depth in depths:
        np.testing.assert_allclose(fitted.at(depth), stored.at(depth), rtol=0.02, atol=1e-3)


def test_calibration_file_round_trip(tmp_path):
    calibration = load_calibration(CALIBRATION / "close_range" / "calibration.json")
    save_calibration(tmp_path / "copy.json", calibration)
    copy = load_calibration(tmp_path / "copy.json")
    for camera, homography in calibration.items():
        np.testing.assert_array_equal(copy[camera].at([50, 100]), homography.at([50, 100]))


def test_identity_calibration_leaves_the_image_unchanged():
    same = LinearHomography(np.eye(3), np.zeros((3, 3)))
    ir = np.arange(48, dtype=np.uint8).reshape(6, 8)
    pixels = map_pixels(np.full((6, 8), 1000.0), {"ir": same, "rgb": same}, (8, 6), (8, 6))
    warped = warp_ir_to_rgb(ir, pixels, (6, 8, 3))
    np.testing.assert_array_equal(warped[1:, 1:], ir[1:, 1:])


@pytest.mark.parametrize("name", ["rgb_150cm.tif", "tof_150cm.tiff", "ir_250cm.tif", "ir_150cm.tif"])
def test_chessboard_is_found_where_the_stored_corners_are(name):
    folder = CALIBRATION / "long_range"
    found = find_chessboard(cv2.imread(str(folder / "images" / name), cv2.IMREAD_GRAYSCALE))
    stored = load_corners(folder / "corners" / f"{name.split('.')[0]}.txt")
    assert np.hypot(*(found - stored).T).mean() < 1.5


def test_hot_spot_ignores_the_sensor_stripe():
    ir = np.zeros((120, 160), np.uint8)
    ir[30:32] = 255
    rows, columns = np.ogrid[:120, :160]
    ir[(rows - 80) ** 2 + (columns - 50) ** 2 < 15**2] = 200
    spot = find_hot_spot(ir)
    assert (round(spot.x), round(spot.y)) == (50, 80)


def test_kettle_overlay_matches_the_reference_picture():
    scene = SCENES / "kettle"
    ir, rgb = load_ir(scene / "ir.tif"), load_rgb(scene / "rgb.tif")
    calibration = load_calibration(CALIBRATION / "close_range" / "calibration.json")
    pixels = map_pixels(
        fill_small_holes(read_depth(scene / "depth.ply")), calibration, ir.shape[1::-1], rgb.shape[1::-1]
    )
    overlay = heat_overlay(rgb, warp_ir_to_rgb(ir, pixels, rgb.shape))

    def coloured(image: np.ndarray) -> np.ndarray:
        image = image.astype(int)
        return image.max(axis=-1) - image.min(axis=-1) > 20

    ours, reference = coloured(overlay), coloured(np.array(Image.open(scene / "overlay.png").convert("RGB")))
    assert (ours & reference).sum() / (ours | reference).sum() > 0.95
