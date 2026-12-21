from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def latest_model_path():
    checkpoints = list((ROOT / "runs" / "detect").glob("*/weights/best.pt"))
    if not checkpoints:
        raise FileNotFoundError("No trained best.pt found under runs/detect.")

    latest = max(checkpoints, key=lambda path: path.stat().st_mtime_ns)
    print(f"Loading model: {latest}")
    return latest
