"""Evaluate a local detection checkpoint and preserve a documented run.

Run from the project root: python -m vision.evaluate --checkpoint PATH
"""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
METRICS = ("precision", "recall", "mAP50", "mAP50_95")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_value(value):
    if isinstance(value, dict):
        return {str(k): json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "tolist"):
        return json_value(value.tolist())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def write_json(path, value):
    path.write_text(json.dumps(json_value(value), indent=2, allow_nan=False) + "\n")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "data/prepared/data.yaml")
    parser.add_argument("--split", choices=("val", "test", "train"), default="val")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="cpu", help="cpu, mps, or CUDA index such as 0")
    parser.add_argument("--conf", type=float, default=0.001)
    parser.add_argument("--iou", type=float, default=0.7, help="NMS IoU; separate from AP matching IoUs")
    parser.add_argument("--max-det", type=int, default=300)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path, default=ROOT / "runs/evaluate")
    args = parser.parse_args()
    for field in ("checkpoint", "data"):
        path = getattr(args, field).expanduser().resolve()
        if not path.is_file():
            parser.error(f"{field} file does not exist: {path}")
        setattr(args, field, path)
    if min(args.imgsz, args.batch, args.max_det) <= 0:
        parser.error("imgsz, batch and max-det must be positive")
    if not 0 <= args.conf <= 1 or not 0 < args.iou <= 1:
        parser.error("conf must be in [0,1] and iou in (0,1]")
    return args


def main():
    args = parse_args()
    started = datetime.now(timezone.utc)
    run = args.output.expanduser().resolve() / (started.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    settings = dict(status="started", started_utc=started.isoformat(), requested=vars(args),
                    command=sys.argv, python=sys.version, platform=platform.platform(),
                    checkpoint_sha256=sha256(args.checkpoint), dataset_yaml_sha256=sha256(args.data),
                    metric_notes="P/R use Ultralytics' F1-selected operating point; AP integrates the confidence sweep. NMS IoU is not the AP matching IoU.")
    packages = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions() if d.metadata["Name"])
    settings["package_versions"] = dict(packages)
    (run / "packages.txt").write_text("".join(f"{name}=={version}\n" for name, version in packages))
    shutil.copyfile(args.data, run / "dataset-config.snapshot.yaml")
    write_json(run / "settings.json", settings)
    print(f"Evaluation output: {run}", flush=True)
    try:
        from ultralytics import YOLO
        model = YOLO(str(args.checkpoint))
        if model.task != "detect":
            raise ValueError(f"Expected a detection checkpoint, got {model.task!r}")
        captured = {}

        def record_validator(validator):
            captured["validator"] = validator
            settings["resolved_validation_args"] = vars(validator.args)
            settings["resolved_dataset"] = validator.data
            settings["actual_device"] = str(validator.device)
            settings["effective_imgsz"] = validator.args.imgsz
            settings["actual_batch_size"] = validator.dataloader.batch_size
            write_json(run / "settings.json", settings)
            dataset = validator.dataloader.dataset
            # Record the actual evaluated image list and label hashes, not just the YAML path.
            with (run / "dataset-manifest.jsonl").open("w") as manifest:
                for image, label in zip(dataset.im_files, dataset.label_files):
                    image, label = Path(image), Path(label)
                    stat = image.stat()
                    entry = dict(image=str(image.resolve()), bytes=stat.st_size,
                                 mtime_ns=stat.st_mtime_ns, label=str(label.resolve()),
                                 label_sha256=sha256(label) if label.is_file() else None)
                    manifest.write(json.dumps(entry) + "\n")
            settings["image_count"] = len(dataset.im_files)

        model.add_callback("on_val_start", record_validator)
        results = model.val(data=str(args.data), split=args.split, imgsz=args.imgsz,
                            batch=args.batch, device=args.device, conf=args.conf, iou=args.iou,
                            max_det=args.max_det, seed=args.seed, deterministic=True,
                            workers=0, half=False, augment=False, plots=True,
                            save_json=True, project=str(run), name="diagnostics", exist_ok=True)
        values = [float(v) for v in results.box.mean_results()]
        if not len(results.box.ap_class_index):
            raise ValueError("No labeled classes evaluated; zero scores would not be meaningful. Check the split and labels.")
        summary = dict(zip(METRICS, values))
        rows = [dict(class_id="all", class_name="all", **summary)]
        for index, class_id in enumerate(results.box.ap_class_index):
            class_id = int(class_id)
            rows.append(dict(class_id=class_id, class_name=results.names[class_id],
                             **dict(zip(METRICS, map(float, results.box.class_result(index))))))
        write_json(run / "metrics.json", dict(overall=summary, per_class=rows[1:],
                                             speed_ms_per_image=results.speed,
                                             ultralytics_results=results.results_dict))
        with (run / "metrics.csv").open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=("class_id", "class_name", *METRICS))
            writer.writeheader()
            writer.writerows(rows)
        settings.update(status="completed", completed_utc=datetime.now(timezone.utc).isoformat(),
                        diagnostic_files=[str(p.relative_to(run)) for p in sorted((run / "diagnostics").rglob("*")) if p.is_file()])
        write_json(run / "settings.json", settings)
        print(json.dumps(summary, indent=2))
        print(f"Saved metrics, settings, dataset manifest and diagnostic plots to {run}")
    except Exception as error:
        settings.update(status="failed", error=f"{type(error).__name__}: {error}",
                        finished_utc=datetime.now(timezone.utc).isoformat())
        write_json(run / "settings.json", settings)
        raise


if __name__ == "__main__":
    main()
