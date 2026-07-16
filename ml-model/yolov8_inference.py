"""
Standalone YOLOv8 crowd-counting inference script.

This mirrors the logic used inside backend/app/ml/detector.py but can be
run independently for testing/demo purposes or offline batch processing
of a folder of stadium images.

Usage:
    pip install ultralytics opencv-python-headless
    python yolov8_inference.py --image path/to/stadium.jpg
    python yolov8_inference.py --folder path/to/images/
"""
import argparse
import glob
import os

from ultralytics import YOLO


def count_people(model, image_path: str) -> int:
    results = model(image_path, classes=[0], verbose=False)  # class 0 = person (COCO)
    return sum(len(r.boxes) for r in results)


def classify(people: int, capacity: int = 500):
    percent = min(100, round((people / capacity) * 100, 1)) if capacity else 0
    if percent < 40:
        return "LOW", percent
    if percent < 75:
        return "MEDIUM", percent
    return "HIGH", percent


def main():
    parser = argparse.ArgumentParser(description="Stadium Guardian AI - YOLOv8 crowd counter")
    parser.add_argument("--image", type=str, help="Path to a single image")
    parser.add_argument("--folder", type=str, help="Path to a folder of images")
    parser.add_argument("--capacity", type=int, default=500, help="Reference capacity for density %")
    args = parser.parse_args()

    print("Loading YOLOv8n model (downloads weights on first run)...")
    model = YOLO("yolov8n.pt")

    targets = []
    if args.image:
        targets.append(args.image)
    if args.folder:
        targets.extend(glob.glob(os.path.join(args.folder, "*.jpg")))
        targets.extend(glob.glob(os.path.join(args.folder, "*.png")))

    if not targets:
        print("Provide --image or --folder.")
        return

    for path in targets:
        people = count_people(model, path)
        density, percent = classify(people, args.capacity)
        print(f"{os.path.basename(path)}: {people} people | {percent}% | {density}")


if __name__ == "__main__":
    main()
