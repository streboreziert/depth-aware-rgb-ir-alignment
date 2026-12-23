# Data

Everything was taken with one fixed set of cameras. The ToF camera is a Basler Blaze.

| Camera | Prefix | Pixels |
|---|---|---|
| Time of flight | `tof` | 640 × 480 |
| Infrared | `ir` | 320 × 240 |
| RGB | `rgb` | 1024 × 768 |

## Calibration

| Folder | Chessboards |
|---|---|
| `calibration/long_range` | at 100, 150, 200 and 250 cm |
| `calibration/close_range` | two boards at closer range, taken with the short range setting of the ToF camera |

A calibration made with one setting of the ToF camera does not work with the other.

| Inside each folder | Contents |
|---|---|
| `images/` | the photos of the board |
| `corners/` | its 7 by 6 inner corners, one `x, y` pair per line |
| `calibration.json` | H(d) = intercept + slope · d for both cameras, from camera pixels to ToF pixels, d in cm |

In the long range file the infrared lines come from the boards at 100 and 250 cm, and the RGB lines
from the boards at 150 and 250 cm.

## Scenes

Each scene has `depth.ply` from the ToF camera, `ir.tif` and `rgb.tif`.

| Scene | Shows | Calibration |
|---|---|---|
| `kettle` | a hot kettle, with the original result in `overlay.png` | `close_range` |
| `shelf` | a shelf with boxes and tools | `long_range` |
| `disc_100cm` | a heated red disc | `close_range` |
| `disc_150cm`, `disc_200cm`, `disc_250cm` | the same disc farther away | `long_range` |
