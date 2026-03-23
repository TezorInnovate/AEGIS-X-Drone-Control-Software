import cv2
import time
import torch

from perception.detector import ObjectDetector
from perception.action_model import ActionClassifier
from torchvision import transforms

from reasoning.rule_engine import RuleEngine
from behavior.decision_manager import DecisionManager


# ---------------------------
# Perception Pipeline
# ---------------------------
class PerceptionPipeline:
    def __init__(self, device="cuda"):
        self.device = device

        self.detector = ObjectDetector("yolov8m.pt")

        self.model = ActionClassifier(num_classes=4).to(self.device).eval().half()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485,0.456,0.406],
                                 std=[0.229,0.224,0.225])
        ])

        self.class_map = {0:"standing", 1:"walking", 2:"talking", 3:"fighting"}

    def predict_actions(self, frame, detections):
        crops = []
        valid_dets = []

        for det in detections:
            x1, y1, x2, y2 = map(int, det["bbox"])
            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                continue
            crops.append(self.transform(crop))
            valid_dets.append(det)

        if not crops:
            return detections

        batch = torch.stack(crops).to(self.device).half()

        with torch.no_grad():
            preds = self.model(batch)
            action_idxs = preds.argmax(dim=1).cpu().tolist()

        for det, idx in zip(valid_dets, action_idxs):
            det["action"] = self.class_map[idx]

        for det in detections:
            if "action" not in det:
                det["action"] = "unknown"

        return detections


# ---------------------------
# Main
# ---------------------------
def main():
    cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    pipeline = PerceptionPipeline(device="cuda")
    rule_engine = RuleEngine()
    decision_manager = DecisionManager()

    prev_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 1️⃣ Detection + Tracking
        detections, results = pipeline.detector.track(frame)

        # 2️⃣ Action Recognition
        detections = pipeline.predict_actions(frame, detections)

        # 3️⃣ Scene Reasoning
        scene_state = rule_engine.build_scene_state(detections)

        # 4️⃣ Behavior Selection
        decision = decision_manager.select_behavior(scene_state)

        # ---------------- Display ----------------
        annotated_frame = results.plot()

        # Draw action labels
        for det in detections:
            x1, y1, x2, y2 = map(int, det["bbox"])
            label = f"ID {det['track_id']} {det['action']}"
            cv2.putText(annotated_frame, label, (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

        # Draw Scene Type
        cv2.putText(annotated_frame,
                    f"Scene: {scene_state.scene_type}",
                    (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    3)

        # Draw Behavior
        cv2.putText(annotated_frame,
                    f"Behavior: {decision['behavior_name']}",
                    (20, 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (255, 0, 0),
                    3)

        # FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if prev_time else 0
        prev_time = curr_time

        cv2.putText(annotated_frame,
                    f"FPS: {fps:.2f}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 255, 0),
                    2)

        cv2.imshow("Drone Surveillance AI - Full Pipeline", annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()