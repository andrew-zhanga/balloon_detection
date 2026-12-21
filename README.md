# Balloon detection and tracking

Balloon tracking with a fine-tuned YOLO11n CV model and servo motors

## Software

- **Model:** Fine-tuned YOLO11n, trained on [balloon_detection v4](https://universe.roboflow.com/hss-1e8zb/balloon_detection-rmj6a/dataset/4) by hss on Roboflow Universe (CC BY 4.0).
- **Vision:** OpenCV captures webcam frames; each frame selects the highest-confidence balloon detection.
- **Control:** Horizontal error drives proportional pan control, with smoothing, a center dead zone, and angle/speed limits.
- **Communication:** Python sends target angles over USB serial to the Arduino. When no balloon is detected, the servo holds its position.

## Hardware prototype

This project uses a pan servo, an Arduino UNO R4 Minima, a USB webcam, and an external 5V servo supply. A Mac runs vision processing and sends angle commands over USB. 

![Circuit Schematic](hardware/wiring.svg)

See the [hardware guide](hardware/README.md) for the circuit schematic and more. Hardware documentation revision: **12/20/2026**.
