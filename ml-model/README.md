# ML Model Notes

Stadium Guardian AI uses a two-tier crowd detection strategy:

1. **Primary: YOLOv8n (ultralytics)** — pretrained COCO person-detection
   model. First run downloads `yolov8n.pt` (~6MB) automatically. Best
   accuracy, GPU-accelerated if available.

2. **Fallback: OpenCV HOG + Linear SVM** — the classic pedestrian detector
   built into OpenCV. Fully offline, no weight download required. The
   backend automatically falls back to this if YOLOv8 weights can't be
   fetched (e.g. no internet access in a sandboxed/offline environment),
   so the API never goes down.

This logic lives in `backend/app/ml/detector.py`. This folder's
`yolov8_inference.py` is a standalone CLI you can use to batch-test the
model against a folder of stadium images outside of the API.

## Crowd Prediction Model

`backend/app/ml/predictor.py` uses `scikit-learn`'s `LinearRegression`
trained on-the-fly against each zone's recent `CrowdHistory` rows to
project occupancy 30 minutes ahead. With fewer than 3 historical points it
falls back to a simple momentum heuristic.

## Improving Accuracy

- Swap `yolov8n.pt` for `yolov8s.pt` / `yolov8m.pt` for higher accuracy at
  the cost of speed.
- Fine-tune on a stadium-specific dataset (see `../dataset/README.md`) for
  better performance on wide-angle CCTV footage and dense crowds.
- Replace the linear regression predictor with an LSTM/Prophet model once
  more historical crowd data is collected in production.
