"""Make a lens file for LichtFeld Studio from a clip of the pattern on a flat screen.

  pip install opencv-python numpy
  python fit_lens.py my_clip.MP4 my_lens.json

Show lens_target_screen_4K.png full screen on a flat TV or monitor, not stretched.
Film it with exactly the camera settings you use for your scene. Hold still for a
second or two in each position: centre, all edges, all corners, tilted, and from
two distances. Aim for 40 positions or more. The corners matter most.

For fisheye and other very wide lenses. The size of the screen does not matter.
"""
import json
import sys

import cv2
import numpy as np

video, out = sys.argv[1], sys.argv[2]

# The pattern: 15 x 8 squares, marker numbers 200 to 259
board = cv2.aruco.CharucoBoard(
    (15, 8), 1.0, 0.72,
    cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_1000), np.arange(200, 260))
settings = cv2.aruco.DetectorParameters()
settings.adaptiveThreshWinSizeMax = 73
settings.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.CharucoDetector(board, cv2.aruco.CharucoParameters(), settings)
corners_3d = board.getChessboardCorners()

# 1. Read the clip and keep the stillest frame of every half second.
#    This takes several minutes for 5K video.
print("reading", video)
cap = cv2.VideoCapture(video)
half_second = max(1, round((cap.get(cv2.CAP_PROP_FPS) or 30) / 2))
views, small_before, best, n = [], None, None, 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(grey, (480, 270), interpolation=cv2.INTER_AREA).astype(np.int16)
    motion = np.abs(small - small_before).mean() if small_before is not None else 1e9
    small_before = small
    if best is None or motion < best[0]:
        best = (motion, grey)
    n += 1
    if n % half_second == 0:
        views.append(best)
        best = None
if not views:
    sys.exit("Could not read " + video)
size = views[0][1].shape[::-1]
limit = np.median([v[0] for v in views]) * 1.5      # leave out the frames in motion

# 2. Find the pattern
points_3d, points_2d = [], []
for motion, grey in views:
    if motion > limit:
        continue
    found, ids, _, _ = detector.detectBoard(grey)
    if ids is None or len(ids) < 12:
        continue
    found = cv2.cornerSubPix(grey, found.reshape(-1, 1, 2).astype(np.float32), (9, 9), (-1, -1), (3, 50, 0.005))
    points_3d.append(corners_3d[ids.ravel()].reshape(1, -1, 3).astype(np.float64))
    points_2d.append(found.reshape(1, -1, 2).astype(np.float64))
print(len(points_2d), "usable views")
if len(points_2d) < 15:
    sys.exit("Too few views. Film more positions, held still, with the pattern in focus.")

# 3. Fit the lens, dropping views that disagree with the rest
flags = 0
for name in ("CALIB_USE_INTRINSIC_GUESS", "CALIB_RECOMPUTE_EXTRINSIC", "CALIB_FIX_SKEW"):
    flags |= getattr(cv2.fisheye, name) if hasattr(cv2.fisheye, name) else getattr(cv2, name)  # OpenCV 4 or 5
stop = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 200, 1e-9)
f = size[0] * 0.46
K, D = np.array([[f, 0, size[0] / 2], [0, f, size[1] / 2], [0, 0, 1.0]]), np.zeros((4, 1))
for _ in range(4):
    _, K, D, turns, moves = cv2.fisheye.calibrate(points_3d, points_2d, size, K, D, flags=flags, criteria=stop)
    miss = []
    for p3, p2, r, t in zip(points_3d, points_2d, turns, moves):
        guess, _ = cv2.fisheye.projectPoints(p3, r, t, K, D)
        miss.append(np.linalg.norm(guess - p2, axis=2).ravel())
    typical = np.array([np.median(m) for m in miss])
    keep = typical < max(1.0, 3 * np.median(typical))
    if keep.all():
        break
    points_3d = [p for p, k in zip(points_3d, keep) if k]
    points_2d = [p for p, k in zip(points_2d, keep) if k]

everywhere = np.vstack([p.reshape(-1, 2) for p in points_2d])
reach = np.linalg.norm(everywhere - [K[0, 2], K[1, 2]], axis=1).max() / np.hypot(size[0] / 2, size[1] / 2)
print("typical miss %.2f pixels, in %d views" % (np.median(np.concatenate(miss)), len(points_2d)))
print("the pattern reached %d%% of the way to the corners%s" % (100 * reach, "" if reach > .85 else " - film more corner positions"))

json.dump({
    "name": "my_lens",
    "projection_model": "OPENCV_FISHEYE",
    "width": size[0], "height": size[1],
    "fx": K[0, 0], "fy": K[1, 1], "cx": K[0, 2], "cy": K[1, 2],
    "distortion_coefficients_k1_k2_k3_k4": D.ravel().tolist(),
}, open(out, "w"), indent=1)
print("saved", out)
