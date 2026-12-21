from pathlib import Path
from ultralytics import YOLO
from .model_path import latest_model_path

ROOT = Path(__file__).resolve().parents[1]
DATA_CONFIG = ROOT / "data" / "prepared" / "data.yaml"

def main():
    model = YOLO(latest_model_path())

    results = model.train(
        data = DATA_CONFIG,
        project = ROOT / "runs" / "detect",
        epochs = 5,
        imgsz = 640,
        device = "mps"
    )

if __name__ == "__main__":
    main()
