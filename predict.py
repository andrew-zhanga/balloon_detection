from pathlib import Path
from ultralytics import YOLO
from model_path import latest_model_path

ROOT = Path(__file__).resolve().parent

def main():
    model = YOLO(latest_model_path())

    model.predict(
        source=ROOT / "balloon_test_4.jpg",
        save=True
    )

if __name__ == "__main__":
    main()
