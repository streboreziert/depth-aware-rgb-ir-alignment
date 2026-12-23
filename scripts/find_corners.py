"""Find the chessboard corners in a calibration image and save them as text.

    python scripts/find_corners.py data/calibration/long_range/images/rgb_150cm.tif rgb_150cm.txt

If a board is missed, --tune opens a window where two sliders set the grey levels. Press
Enter to search, S to save and Q to quit.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2

from alignment.homography import CORNER_GRID, save_corners
from alignment.targets import find_chessboard, three_levels

WINDOW = "Chessboard corners"
ENTER, ESCAPE = 13, 27


def tune(grey, out: Path) -> None:
    cv2.namedWindow(WINDOW)
    cv2.createTrackbar("Lower", WINDOW, 50, 255, lambda _: None)
    cv2.createTrackbar("Upper", WINDOW, 200, 255, lambda _: None)
    shown_levels, corners = None, None

    while True:
        levels = sorted(cv2.getTrackbarPos(name, WINDOW) for name in ("Lower", "Upper"))
        if levels != shown_levels:
            shown_levels, corners = levels, None
        image = three_levels(grey, *levels)
        preview = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        if corners is not None:
            cv2.drawChessboardCorners(preview, CORNER_GRID, corners.reshape(-1, 1, 2), True)
        cv2.imshow(WINDOW, preview)

        key = cv2.waitKey(30) & 0xFF
        if key == ENTER:
            corners = find_chessboard(image)
            print("Chessboard found" if corners is not None else "Chessboard not found")
        elif key == ord("s") and corners is not None:
            save_corners(out, corners)
            print(f"Saved {out}")
        elif key in (ord("q"), ESCAPE):
            break
    cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("image", type=Path)
    parser.add_argument("out", type=Path, help="text file for the corners")
    parser.add_argument("--tune", action="store_true", help="set the grey levels by hand")
    args = parser.parse_args()

    grey = cv2.imread(str(args.image), cv2.IMREAD_GRAYSCALE)
    if grey is None:
        parser.error(f"cannot read {args.image}")
    if args.tune:
        tune(grey, args.out)
        return
    corners = find_chessboard(grey)
    if corners is None:
        parser.exit(1, "Chessboard not found. Try --tune.\n")
    save_corners(args.out, corners)
    print(f"Saved {len(corners)} corners in {args.out}")


if __name__ == "__main__":
    main()
