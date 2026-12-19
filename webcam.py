from pathlib import Path
import cv2 as cv
from ultralytics import YOLO
from model_path import latest_model_path

ROOT = Path(__file__).resolve().parent

def main():
    model = YOLO(latest_model_path())
    cap = cv.VideoCapture(0)

    try:
        if not cap.isOpened():
            raise RuntimeError("Cannot open camera. Check camera permissions.")

        while True:
            ret, frame = cap.read()
            if not ret:
                print("Could not receive a camera frame")
                break

            results = model.predict(source=frame, conf=0.5, verbose=False)
            annotated_frame = results[0].plot()
            cv.imshow("Balloon detector - press Q to quit", annotated_frame)

            if cv.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv.destroyAllWindows()

if __name__ == "__main__":
    main()
