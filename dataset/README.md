# Dataset

This folder is a placeholder for stadium crowd imagery used to validate or
fine-tune the crowd detection model.

## Suggested public datasets for training/testing

- **ShanghaiTech Crowd Counting Dataset** — dense crowd counting benchmark.
- **JHU-CROWD++** — large-scale crowd counting dataset with varied density.
- **Mall Dataset** — pedestrian counting in shopping mall CCTV footage.
- **UCF-QNRF** — dense crowd images from real-world events.

## Folder structure (once populated)

```
dataset/
├── images/
│   ├── gate_a_sample1.jpg
│   ├── gate_a_sample2.jpg
│   └── ...
├── annotations/
│   └── labels.csv
└── README.md
```

## Note

No proprietary or copyrighted stadium footage is bundled with this
submission to keep the repository lightweight (<10MB) and to respect
image licensing. Use `ml-model/yolov8_inference.py` with your own sample
images to test detection locally.
