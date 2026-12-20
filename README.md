# Balloon detection and tracking

Balloon tracking with a fine-tuned YOLO11n CV model and servo motors

## Hardware prototype

The current prototype uses one pan servo, an Arduino UNO R4 Minima, a USB webcam, and an external 5V servo supply. A Mac runs vision processing and sends angle commands over USB. Tilt is not connected.

![Pan-only hardware wiring](hardware/wiring.svg)

See the [hardware guide](hardware/README.md) for the connection table, parts list, mounting notes, and build status. The [bill of materials](hardware/bom.csv) is also available as CSV. Hardware documentation revision: **2026-12-20**.
