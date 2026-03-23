from ultralytics import YOLO
import torch


class ObjectDetector:
    def __init__(self, model_path="yolov8m.pt"):
        print("Loading YOLOv8m model with ByteTrack...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = YOLO(model_path)
        self.model.to(self.device)
        print(f"Model loaded on {self.device}")

    def track(self, frame):
        results = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            verbose=False
        )[0]

        detections = []

        if results.boxes.id is not None:
            for box, track_id in zip(results.boxes, results.boxes.id):
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].tolist()

                detections.append({
                    "track_id": int(track_id),
                    "class_id": cls_id,
                    "confidence": conf,
                    "bbox": xyxy
                })

        return detections, results