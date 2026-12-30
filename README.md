# Data and results from testing RealityScan and LichtFeld to make Gaussian Splats

I captured nine video clips with a GoPro Hero 9 of an outdoor area, and tried different methods to make the best splat. I'll describe what worked and what didn't, and how long it took on an RTX 5060.

The clips add up to 23.5 minutes of walking among trees, grass, gravel and leaf litter. They were recorded at 5K with the Wide lens and stabilization off, and processed on the 8 GB version of the card.

![Two views of the scene, photo on the left, splat on the right](images/hero.jpg)

*Photo on the left, final splat on the right. The final splat was trained on all photos, including these two. All scores below are based on photos that were withheld from training.*

## Main results

- RealityScan's alignment was found to be random, to an extent I did not expect. The same 3,172 photos were aligned four times with identical settings. One run was good, two contained more than 100 misplaced photos, and one was unusable, with 974 photos more than 1 m out of position. No warning was given by the program.
- Photos are treated by RealityScan as an unordered set, even when they were extracted from a video. The fact that frame 101 was recorded right after frame 100 is not used.
- In LichtFeld, a video is treated as continuous, and the camera is followed from frame to frame. Three identical runs agreed to within 7 mm.
- RealityScan was not needed. The best RealityScan alignment, which was made by joining two runs, was matched by LichtFeld alone at the same training length.
- A lens file is essential for wide lenses. The typical camera position error was 24 m without one and 3 cm with one.
- The largest gains in training came from more steps, and from increasing the number of gaussians from 2.5 to 5 million. Most other settings had almost no effect.

## Recommended procedure

[LichtFeld Studio](https://github.com/MrNeRF/LichtFeld-Studio) 0.5.5 and an NVIDIA card with 8 GB were sufficient for everything described here.

1. **Recording.** Stabilization should be off. White balance and exposure should be locked if the camera allows it. The area should be walked slowly, and the path should cross itself several times.
2. **Lens file.** For a Hero 9 at 5K, 30 fps, Wide, stabilization off, [this file](gopro_hero9_wide_lens.json) can be used. For other cameras, a lens file can be made from a clip of a test pattern with [`fit_lens.py`](fit_lens.py) ([instructions](#making-a-lens-file)).
3. **Processing.** [`video_to_splat.py`](video_to_splat.py) is opened in LichtFeld's Python editor, the file names are entered at the top, and the script is run. The video is tracked, the photos are selected, and the splat is trained.
4. **First result.** 90,000 steps are enough to judge the footage. About 2.5 hours were needed, including tracking.
5. **Final result.** For the best quality, `STEPS = 300_000` is used. About 9 hours were needed.

The following settings are used by the script:

| Setting | Value | Reason |
|---|---|---|
| Tracking width | 2,560 px | Sharper than the default 1,920 |
| Tracking workers | 1 | Repeatable and more accurate. Can only be set from a script |
| Photos | Original fisheye, not flattened | Sharper splat |
| Gaussians | 5 million | 2.5 million is visibly softer, 6 million is no better |
| Steps | 90,000, then 300,000 | Largest gain in training |
| DSSIM weight | 0.4 | Slightly sharper than the default 0.2 |
| Pose Refinement | On | Slightly sharper |
| All others | Default | [Little or no effect](#other-settings) |

## How image quality was measured

Some photos were withheld from training, and the splat was then rendered from the same viewpoints and compared with them. Two scores are commonly used:

- **SSIM** (structural similarity) compares brightness, contrast and texture in small patches of the two pictures. A value of 1.00 means that they are identical.
- **PSNR** (peak signal-to-noise ratio) is based on the average color error of all pixels and is expressed in decibels. Higher is better.

The effect of deliberate damage to a photo is shown below:

![One photo blurred, darkened and shifted, with the scores under each version](images/scores_explained.jpg)

PSNR drops sharply when a picture is only darker, although no detail is lost. Both scores drop when a picture is shifted by a pixel or two. Each rendered picture was therefore lined up with its photo before it was scored.

The same scores for real splats of one spot:

![The same spot from five splats and the photo, with scores](images/scores_real_splats.jpg)

The first splat is unusable, yet its PSNR is almost the same as that of the third (21.0 and 21.1 dB). The two are clearly separated by SSIM (0.39 and 0.62). SSIM was therefore used for all conclusions.

For this scene, the numbers can be read as follows:

- When a training run was repeated, SSIM changed by about 0.002. Differences of that size are not meaningful.
- A difference of 0.01 is hard to see. A difference of 0.03 to 0.05 is visible in leaves and gravel.
- Scores are kept low by leaves and grass. A value of 0.65 would be poor for a room, but was among the best obtained here.

Unless stated otherwise, scores are averages over about 60 withheld photos, with the sky excluded.

## Repeatability of RealityScan

![Top view of the camera path from four RealityScan runs and from LichtFeld](images/camera_path_runs.png)

*Camera path seen from above. Each dot is one photo. Photos shown in red were placed more than 1 m from their true position.*

| Same photos, same settings | Photos placed | Typical error | More than 1 m off |
|---|---|---|---|
| RealityScan, run 1 | 2,930 of 3,172 | 3 cm | 136 |
| RealityScan, run 2 | 3,031 | 14 cm | 18 |
| RealityScan, run 3 | 2,852 | 30 cm | **974** |
| RealityScan, run 4 | 2,998 | 4 cm | 272 |
| LichtFeld, every run | 3,084 | 3 cm | **0** |

Almost as many photos were placed in the failed run as in the others, so the failure is not revealed by the photo count. It only becomes visible in the finished splat:

![Photo, splat from a good RealityScan run, splat from a bad run](images/realityscan_luck.jpg)

*Middle: a good run. Right: the failed run. The photos and training settings were the same.*

Similar behavior was seen with short clips. Two clips were aligned repeatedly with identical settings:

![Error of 19 RealityScan runs on two clips, from 2 cm to 16 m](images/repeat_runs.png)

*Each dot is one run. The error of the worst run was more than 100 times that of the best run, for both clips.*

No random seed setting was found in RealityScan, so a good run cannot be repeated on purpose. If RealityScan is used, the following is recommended:

- The alignment should be run at least five times, and the results compared.
- The result should be checked against measured points. Printed markers with known positions were used here.
- The detector sensitivity should be set to High. In a single full attempt at Medium, only 229 of 3,172 photos were placed in the largest piece.

The difference between the programs can be explained by how photos are matched. In RealityScan, all photos are searched for matching details in no particular order. The lack of sequential matching has been [confirmed by Epic staff](https://forums.unrealengine.com/t/sequential-image-alignment/2757155). In a wooded area, one patch of leaves is easily mistaken for another. In LichtFeld, the order of the video is used, so the approximate camera position is always known.

## Tracking with a single worker in LichtFeld

By default, several clips are tracked at once in LichtFeld, and the pieces are joined afterwards. Two identical runs were found to differ by 7 cm, and the joining step was suspected. Tracking was therefore repeated with a single worker, so that all clips were processed one after the other, as one long recording.

| Nine clips, 2,560 px | Several workers (default) | One worker |
|---|---|---|
| Difference between identical runs | 7 cm, up to 21 cm | **0.2 mm, up to 7 mm** |
| Typical distance from the true path | 7 to 8 cm | **3 cm** |
| Photos within 25 cm | 85 to 97% | **99.5%** |
| Places recognized on a second visit | 0 | **45** |
| Time | 11 min | 20 min |

The improvement is probably explained by the fourth row. When the clips are treated as one recording, places that are visited twice are recognized, and the path in between is corrected.

The splat was improved as well. With the same training, SSIM rose from 0.54 to 0.56 and was higher in 46 of 62 views:

![Photo, splat with default tracking, splat with one worker](images/one_worker.jpg)

It is not known why this setting is missing from LichtFeld's window. My guess is that it is regarded as a speed setting: tracking is almost twice as fast with several workers, and little may be gained from a single worker when only one clip is used. The final adjustment of the path is also limited to 30 seconds in the window. In the script, 120 seconds are allowed.

No position was found for 88 of the 3,172 photos, mostly in the first seconds of a clip. Recording should therefore be started a few seconds early.

## Effect of the lens file

Straight lines are bent by a wide lens. The lens file describes how:

![A frame as filmed and the same frame flattened](images/fisheye_and_flat.jpg)

In LichtFeld, the lens is supplied as a separate file, and the video and photos are left unchanged. The file is used both for tracking and for training. Photos do not need to be flattened first.

![Top view of the camera path without a lens file, with an approximate one, with a measured one, and without gyro](images/lens_and_gyro_paths.png)

| Lens file | Typical camera error |
|---|---|
| None (an ordinary lens is assumed) | **24 m** (failed) |
| Approximate, estimated by RealityScan from the footage | 6 cm |
| Measured | **3 cm** |

Tracking succeeded with any reasonable lens file. A sharper splat was obtained with the measured one. In the comparison below, only the lens was changed:

![Photo, splat with an approximate lens, splat with a measured lens](images/lens_effect_splat.jpg)

*SSIM rose from 0.55 to 0.59 with the measured lens and was higher in all 59 views.*

Both lens files were checked against a filmed test pattern. The approximate file was off by about 1 pixel in most of the picture and by 16 pixels in the far corners. The measured file was off by 0.3 pixels, and by 0.6 pixels in the corners.

In RealityScan, the lens is estimated by the program, with a formula that is too simple for the far corners of a wide lens. Photos can also be flattened with a separate lens file before they are imported. In a single test, more photos were placed this way (3,074), but accuracy was not improved.

Automatic lens estimation is mentioned in LichtFeld's documentation. It was not tested.

### Making a lens file

1. [`lens_target_screen_4K.png`](lens_target_screen_4K.png) is shown full screen on a flat TV or monitor.
2. The screen is filmed with exactly the camera settings that will be used for the scene. The camera is held still for a second or two at each position: center, edges, all four corners, tilted, and from two distances. At least 40 positions are needed.
3. The lens file is created with `python fit_lens.py my_clip.MP4 my_lens.json`.

About two minutes of video are needed, and about ten minutes of processing for 5K. The script is intended for fisheye and very wide lenses only. The file can be reused for the same camera, lens, resolution and stabilization setting.

## Fisheye or flattened photos

![Photo, splat from flattened photos, splat from original fisheye photos](images/fisheye_vs_flattened.jpg)

When photos are flattened, their edges are cut off and the rest is stretched. LichtFeld can be trained directly on fisheye photos, and a sharper result was obtained: SSIM was 0.55 instead of 0.53, and higher in 53 of 62 views.

## Effect of the gyroscope and accelerometer

Motion data is recorded by action cameras and is read by LichtFeld from GoPro files.

| | Typical camera error | Marker sightings within 25 cm |
|---|---|---|
| Gyro on | 3 cm | 18 of 18 |
| Gyro off | 6 cm | 17 of 18 |

A small gain was obtained with motion data. It is not essential: all nine clips were tracked successfully without it, as shown in the map above.

## Effect of training time

![Photo and splats after 30,000, 90,000 and 300,000 steps](images/training_length.jpg)

*\* 2.5 million gaussians were used for the 30,000-step splat, and 5 million for the others.*

| Steps | Gaussians | Time | SSIM |
|---|---|---|---|
| 30,000 | 2.5 million | 56 min | 0.57 |
| 90,000 | 2.5 million | 2 h 20 min | 0.58 |
| 90,000 | 5 million | 2 h 13 min | 0.61 |
| 300,000 | 5 million | 8 h 12 min | **0.64** |

The 300,000-step splat scored higher than the 90,000-step splat in 60 of 62 views. For about 3,000 photos, LichtFeld's own full training plan is about 306,000 steps. Longer runs were not tested.

## Effect of the number of gaussians

![Photo, 2.5 million, 5 million and 6 million gaussians](images/gaussian_count.jpg)

| Gaussians | SSIM after 90,000 steps | Compared with 5 million |
|---|---|---|
| 2.5 million | 0.58 | Lower in all 62 views |
| 5 million | **0.61** | |
| 6 million | 0.61 | Higher in 18 of 62 views |

A clear gain was obtained from 2.5 to 5 million gaussians. No difference can be seen between 5 and 6 million. Up to 6.9 GB of graphics memory was used with 5 million, and 7.4 GB with 6 million.

## Settings with a small gain

**Pose Refinement.** Each camera is adjusted slightly while the splat is trained. The cameras were moved by about 1 cm. SSIM rose from 0.61 to 0.62 and was higher in 49 of 62 views.

![Photo, fixed camera positions, refined camera positions](images/pose_refinement.jpg)

**DSSIM weight 0.4.** More weight is given to texture and less to exact color. SSIM rose from 0.53 to 0.54 and was higher in 55 of 62 views.

![Photo, DSSIM weight 0.2 and 0.4](images/structure_weight.jpg)

## Other settings

Each row is one training run with a single change, 2.5 million gaussians and 30,000 steps. Scores were averaged over 383 withheld photos. With LichtFeld's defaults, SSIM was 0.529 and PSNR 19.97.

| Change | SSIM | PSNR | Verdict |
|---|---|---|---|
| None (run repeated) | about ±0.002 | about ±0.1 | Random variation |
| DSSIM weight 0.6 | +0.010 | −0.36 | Sharper than 0.4, but colors drift |
| PPISP instead of exposure correction | +0.001 | +0.04 | No difference |
| Mip Filter on | +0.001 | +0.02 | No difference |
| Bilateral Grid instead of exposure correction | 0.000 | −0.25 | No difference |
| Calibration Correction off | 0.000 | +0.02 | No difference, trains 10% faster |
| Exposure correction off | −0.002 | −0.17 | No difference |
| SH degree 2 instead of 3 | −0.003 | −0.13 | Slightly worse |
| MCMC instead of MRNF | −0.010 | +0.07 | Slightly worse |
| IGS+ instead of MRNF | −0.033 | −1.06 | Clearly worse |

White balance was fixed, and all clips were recorded on one sunny day. The exposure settings may matter more when the light changes.

## Selecting frames

The frames selected by LichtFeld were at least as good as those from a specialized tool that selects sharp, evenly spaced frames:

| Frames selected by | Photos | SSIM |
|---|---|---|
| Specialized tool | 3,072 | 0.571 |
| LichtFeld | 2,699 | 0.577 |

The difference is small enough to be random, but fewer photos and one tool less were needed.

![Photo, splat from an external frame selector, splat from LichtFeld's own frames](images/final_vs_lichtfeld_only_frames.jpg)

## Use of an AI assistant

LichtFeld Studio has a built-in MCP server, through which it can be operated by an AI assistant. The area was filmed and the goals were set by me. The tests were planned, run and scored by Claude, a large language model, which also chose and changed all settings. I would never have sat through dozens of long runs by hand.

## Limitations

- **One scene.** One sunny outdoor area, one GoPro and one PC were used. Results may differ indoors or with moving people.
- **Postshot**, one of the best-known splat programs, was not tested. Only the demo was available, which cannot save.
- **Brush** was tried only briefly. Leaves were messier than with LichtFeld, but the settings were not matched.
- **Direct video import into RealityScan** was not tested. Frames extracted from the video were used.
- **More than 6 million gaussians**, and other graphics cards, were not tested.

The reference for the true camera position was made by joining and refining two RealityScan runs. It was checked against 18 sightings of printed markers with measured positions, and all 18 were within 25 cm. If either program is favored by this reference, it is RealityScan.

Even in the best splat, shaded grass close to the camera is soft, as are thin leaves against a bright sky.

## Terms and abbreviations

| Term | What it means |
|---|---|
| **Gaussian splat (3DGS)** | A 3D scene made of millions of soft, colored blobs ("gaussians"). Training moves, resizes and recolors them until pictures of the splat match the photos. |
| **Steps** (iterations) | One step compares the splat with one photo and corrects it a little. |
| **Alignment, tracking** | Working out where the camera was for every photo. Everything else depends on it. |
| **SfM** (structure from motion) | Alignment from a set of photos, by matching details between them. RealityScan does this. |
| **SLAM** (simultaneous localization and mapping) | Alignment that follows a video frame by frame while building a map. LichtFeld does this. |
| **Loop closure** | Recognizing a place that has been visited before, and correcting the path with it. |
| **COLMAP dataset** | A common folder format for photos plus camera positions. |
| **SSIM** (structural similarity) | Compares brightness, contrast and pattern in small windows of two pictures, then averages. 1 is identical. |
| **DSSIM** | SSIM turned into an error, so 0 is identical. The "DSSIM weight" sets how much training listens to it, compared with plain color error. |
| **PSNR** (peak signal-to-noise ratio) | 10 × log10(255² ÷ average squared color error), in decibels. 3 dB more means half the squared error. |
| **LPIPS** (learned perceptual image patch similarity) | Lets a neural network trained on human judgments compare two pictures. Lower is better. It mostly agreed with SSIM here. |
| **MRNF, MCMC, IGS+** | LichtFeld's three methods for deciding where to add and remove gaussians. MRNF is the default; no official long form was found. MCMC is Markov chain Monte Carlo, which treats gaussians as random samples. IGS+ is [ImprovedGS+](https://arxiv.org/abs/2603.08661), which its authors report as better than MCMC on standard test scenes. |
| **SH** (spherical harmonics) | Lets a gaussian change color with the viewing direction, for shine and reflections. A higher degree allows more change. |
| **PPISP** | [Physically-Plausible ISP](https://arxiv.org/abs/2601.18336): models exposure, white balance, dark corners and tone curve like a real camera. ISP is image signal processing. |
| **Bilateral Grid** | A flexible color correction for each photo. |
| **Mip Filter** | Prevents shimmer when fine detail is seen from far away. |
| **Pose** | Position and direction of a camera. |
| **MCP** (Model Context Protocol) | A standard way for AI assistants to operate programs. |
| **LLM** (large language model) | The kind of AI behind assistants such as Claude or ChatGPT. |

## Files

| File | What it is |
|---|---|
| [`video_to_splat.py`](video_to_splat.py) | Runs inside LichtFeld Studio: video in, splat out |
| [`fit_lens.py`](fit_lens.py) | Makes a lens file from a clip of the pattern |
| [`lens_target_screen_4K.png`](lens_target_screen_4K.png) | The pattern to film |
| [`gopro_hero9_wide_lens.json`](gopro_hero9_wide_lens.json) | Lens file for the GoPro HERO9, 5K (5120 × 2880), Wide, stabilization off |

Tested with LichtFeld Studio 0.5.5, RealityScan 2.2, Windows, RTX 5060 8 GB and 32 GB of memory, December 2026.
