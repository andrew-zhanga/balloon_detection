# Documented balloon-detector evaluation

Run from the project root with a specific trained detection checkpoint:

```bash
.venv/bin/python -m vision.evaluate \
  --checkpoint runs/detect/train-3/weights/best.pt \
  --data data/prepared/data.yaml --split val --imgsz 640 --device cpu
```

Replace the checkpoint with the weights you intend to document. Use `--split test` for a held-out test run after model selection. Do not tune settings against that test set. Use `--device mps` or `--device 0` if you deliberately want Apple GPU or CUDA; CPU is the default. `--batch`, `--conf`, `--iou`, `--max-det`, and `--seed` are configurable. There is no automatic checkpoint selection or training.

Each invocation creates a unique directory under `runs/evaluate/`:

- `metrics.json` and `metrics.csv`: overall and per-class precision, recall, mAP50 and mAP50-95. Scores are fractions from 0 to 1.
- `diagnostics/`: Ultralytics precision-recall, F1/confidence, precision/confidence and recall/confidence curves, confusion matrices and sample label/prediction images when produced by the installed version; prediction JSON is enabled too.
- `settings.json`: requested and resolved validation settings, checkpoint and dataset YAML paths and SHA-256 hashes, split, image size, device, timestamps, package versions, metric interpretation and run status. Failed evaluations are marked failed, not presented as completed results.
- `packages.txt`: installed distribution versions for documenting the environment.
- `dataset-config.snapshot.yaml`: exact input YAML; its original absolute path is retained in settings. This snapshot is a record, not necessarily a portable dataset config.
- `dataset-manifest.jsonl`: actual evaluated image paths, sizes and modification times plus corresponding label paths/hashes. Image content is not hashed or copied; preserve/version the source dataset separately for exact reproduction.

Precision and recall are Ultralytics' summary values at its F1-selected confidence operating point. They are not automatically the webcam application's operating-point metrics. AP integrates a confidence sweep: retain the default low `--conf 0.001` for standard evaluation. `--iou 0.7` controls non-maximum suppression, not AP matching. mAP50 uses matching IoU 0.50; mAP50-95 averages 0.50 through 0.95 in 0.05 steps.

The existing prepared dataset contains train, val and test entries. Use the same checkpoint, dataset version, split, image size, package versions and validation settings for comparisons. Deterministic settings improve repeatability but do not promise identical results across hardware or software versions.

A completed validation run on 2026-12-28 evaluated 859 images at image size 640 with Ultralytics 8.4.239. See [the published run summary](evaluation-results.json) for the selected metrics, checkpoint hash and settings. Full local evaluation outputs remain under `runs/evaluate/`.
