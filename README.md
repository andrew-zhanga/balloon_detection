# Balloon detection and tracking

Balloon tracking with a custom-trained CV model and servo motors

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Download version 4 of the [hss balloon_detection dataset](https://universe.roboflow.com/hss-1e8zb/balloon_detection-rmj6a/dataset/4) in YOLOv8 format and extract it into `data/balloons/`. The export has 8,576 images including augmented copies. Source classes are `balloon`, `blueballoon`, `notballoon`, and `redballoon`.

Dataset attribution: hss via Roboflow Universe, version 4, listed license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dataset photos and generated annotations are not included in this repository.

Run from the project root:

```sh
python explore_data.py
```

The script currently loads a particular sample image and writes `result.txt`, then converts `data/balloons/train/labels/` into `data/staging/labels/`. Rerunning overwrites matching staging label files. Validation/test annotation conversion and final dataset splitting are not yet implemented. Image-display and webcam experiments are currently commented out.

## Development

`explore_data.py` contains the current implementation. `balloon_detection.code-workspace` opens the project in VS Code. The Python environment, downloaded dataset, generated files, and archived assistant reference implementations stay local.

For future progress commits, review your changes first:

```sh
git status
git diff
git add explore_data.py README.md
git commit -m "Describe the progress made"
git push
```

Add other source files explicitly as you create them. Commit messages should describe real changes; commits do not need to happen every day.
