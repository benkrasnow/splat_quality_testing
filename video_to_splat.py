"""Walking video to gaussian splat, using LichtFeld Studio only.

How to run: open LichtFeld Studio, open its Python editor, paste this file,
change the settings below and press Run. The work happens in the background;
progress is printed and also written to log.txt in OUTPUT.
Written for and tested with LichtFeld Studio 0.5.5 on Windows.
"""
import os
import threading
import time
import traceback

import lichtfeld as lf

# ---------------------------------------------------------------- settings
VIDEOS = [r"C:\capture\clip1.MP4", r"C:\capture\clip2.MP4"]  # clips that overlap
LENS_FILE = r"C:\capture\my_lens.json"                       # see gopro_hero9_wide_lens.json
OUTPUT = r"C:\capture\splat"                                 # a new, empty folder

STEPS = 90_000            # 90,000 for a good look, 300,000 for the best result
MAX_GAUSSIANS = 5_000_000
USE_GYRO = True           # set to False if the camera has no motion sensor
# -------------------------------------------------------------------------


def log(*words):
    line = time.strftime("%H:%M:%S ") + " ".join(str(w) for w in words)
    print(line)
    with open(os.path.join(OUTPUT, "log.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def empty_project():
    lf.new_project(discard_changes=True, stop_training=True)
    time.sleep(8)


def track_video(dataset):
    """Find the camera path and write the chosen photos as a COLMAP dataset."""
    session = lf.slam.Session()
    session.start(
        VIDEOS[0],
        videos=VIDEOS,
        calibration=LENS_FILE,
        width=2560,                           # the window's default is 1920
        fps=30.0,
        realtime=False,                       # use every frame, however long it takes
        use_orientation=USE_GYRO,
        depth_detail=False,                   # only the camera path is needed
        no_dense=True,
        final_sparse_ba_budget_seconds=120.0, # the window uses 30
        parallel_submap_workers=1,            # not in the window; makes runs repeatable
    )
    state = {}
    while True:
        time.sleep(2)
        state = session.snapshot() or state
        if state and not state.get("running", True):
            break
    if state.get("error"):
        raise RuntimeError(state["error"])
    log("tracked", len(session.trajectory()), "video frames")
    photos = session.propose_keyframes()      # sharp, evenly spaced photos
    session.export_colmap(dataset, frame_selection=photos, undistort=False)  # keep the fisheye
    session.stop()


def wait_for(*states):
    while str(lf.trainer_state()) not in states:
        if str(lf.trainer_state()) == "error":
            raise RuntimeError(lf.trainer_error())
        time.sleep(2)


def train(dataset):
    lf.load_file(dataset, is_dataset=True, output_path=OUTPUT, max_width=3840)
    wait_for("ready")
    p = lf.optimization_params()
    # Fit LichtFeld's whole training plan into STEPS. Setting only the number of
    # steps would cut the plan off partway.
    p.iterations = round(p.stop_refine / 0.95)
    p.set_scaled_iterations(STEPS, True)
    p.max_cap = MAX_GAUSSIANS
    p.lambda_dssim = 0.4
    p.pose_opt = True
    p.enable_eval = False                     # use every photo for training
    log("training", p.iterations, "steps, refinement until", p.stop_refine)
    lf.start_training()
    time.sleep(30)
    wait_for("finished", "completed")
    ply = os.path.join(OUTPUT, "splat.ply")
    lf.export_scene(0, ply, ["Model"], 3)
    log("exporting", ply)


def main():
    try:
        os.makedirs(OUTPUT, exist_ok=True)
        dataset = os.path.join(OUTPUT, "dataset")
        empty_project()
        track_video(dataset)
        empty_project()
        train(dataset)
        log("done")
    except Exception:
        log("FAILED", traceback.format_exc())


threading.Thread(target=main, daemon=True).start()
