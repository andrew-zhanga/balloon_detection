# Balloon Detection and Tracking

This project uses a fine-tuned computer vision model to track a balloon by panning a servo-mounted camera.

![Camera-to-servo information flow](docs/flow.svg)

## Project structure

| Path | Contents |
| --- | --- |
| `vision/` | Model training, dataset preparation, and model loading |
| `control/` | Pan controller and Arduino USB communication |
| `arduino/` | Servo firmware |
| `docs/` | Flowchart and circuit schematic |
| `tests/` | Controller tests |
| `webcam.py` | Starts the webcam tracker and connects the components |

## Running

From the project folder, run:

```bash
.venv/bin/python webcam.py --port auto --paused
```

The `Track Balloon.command` launcher also works. For training, use `.venv/bin/python -m vision.train`; to prepare a new dataset, use `.venv/bin/python -m vision.split_dataset`. In VS Code, the **Run and Debug** menu has configurations for tracking, training, and dataset preparation.

Local `data/`, `runs/`, and `.venv/` stay at the project root and are excluded from Git.

## Evaluation

![Precision, recall and mAP@50 for our detector alongside published Roboflow context](docs/evaluation-comparison.svg)

**Note:** These results use different datasets and evaluation setups and are not directly comparable. Our YOLO11n was evaluated on the local single-class validation split prepared from dataset v4; the [published Roboflow YOLOv8s model](https://universe.roboflow.com/hss-1e8zb/balloon_detection-rmj6a) is associated with dataset v1 and a different class setup. Its numbers are included for context, not as a controlled benchmark.

Our validation results: **81.9% precision, 81.9% recall, and 86.3% mAP@50**, evaluated on **859 images at image size 640**, using `runs/detect/train-3/weights/best.pt` and Ultralytics **8.4.239**. Overlapping balloon clusters remain a challenging case. [Saved results and run settings](docs/evaluation-results.json).

Run a documented evaluation with an explicit checkpoint:

```bash
.venv/bin/python -m vision.evaluate --checkpoint runs/detect/train-3/weights/best.pt --split val --imgsz 640
```

Replace the checkpoint path as needed. Results, plots, dataset manifest and run settings are saved under `runs/evaluate/`. See [evaluation documentation](docs/evaluation.md) for outputs and metric interpretation.

## Software

- **Model:** Fine-tuned YOLO11n, trained on [balloon_detection v4 dataset](https://universe.roboflow.com/hss-1e8zb/balloon_detection-rmj6a/dataset/4) by hss on Roboflow (CC BY 4.0).
- **Vision:** OpenCV captures webcam frames; each frame displays the balloon with the highest-confidence score.
- **Control:** Horizontal error drives proportional pan control, with smoothing, a center dead zone, and angle/speed limits.
- **Communication:** Python sends angles over USB serial to the Arduino. Servo holds still absent balloon detection.
- **Functionality:** (space) to start detection, (q) to quit, (r) to reverse tracking direction

## Hardware

![Circuit Schematic](docs/wiring.svg)

| Qty | Item | Purchase link |
| --- | --- | --- |
| 1 | Arduino UNO R4 Minima | [Arduino](https://store-usa.arduino.cc/products/uno-r4-minima) |
| 1 | Adafruit Ultra Tiny USB Camera | [DigiKey](https://www.digikey.com/en/products/detail/adafruit-industries-llc/5733/21839820) |
| 1 | TowerPro SG92R micro servo | [Adafruit](https://www.adafruit.com/product/169) |
| 1 | Pan-Tilt Kit | [Adafruit](https://www.adafruit.com/product/1968) |
| 1 | 5V 2A power supply | [Adafruit](https://www.adafruit.com/product/276) |
| 1 | Breadboard-friendly 2.1 mm DC barrel jack | [Adafruit](https://www.adafruit.com/product/373) |
| 1 | Jumper wires, 20 × 150 mm | [Adafruit](https://www.adafruit.com/product/1957) |
| 1 | USB-C to USB-C cable, 1 m | [Adafruit](https://www.adafruit.com/product/4199) |
| 1 | Solderless breadboard | [Adafruit](https://www.adafruit.com/product/239?gad_source=1&gad_campaignid=23986111167&gbraid=0AAAAADx9JvTwhX4pexYJu_k1ZvtpCAZWv&gclid=Cj0KCQiAlp7ZBhCRARIsANkTOwLpzA3JI7NMfbA4w2nME1eriGLQYnsA-HRNhVXZo65zqC6WnU6TGvAaAvGKEALw_wcB) |
| 1 | Mac laptop | — |
| 1 | Balloon | — |

![Hardware assembly](docs/hardware-assembly.jpg)

**Documentation revision:** 12/20/2026

