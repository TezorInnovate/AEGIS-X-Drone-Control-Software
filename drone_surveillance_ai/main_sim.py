import cv2
import time
import torch
import numpy as np

from perception.detector import ObjectDetector
from perception.action_model import ActionClassifier
from torchvision import transforms

from reasoning.rule_engine import RuleEngine
from behavior.decision_manager import DecisionManager
from simulator.simulator import DroneSimulator2D
from drone_logs.logger import IntelligentLogger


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

        self.class_map = {
            0: "standing",
            1: "walking",
            2: "talking",
            3: "fighting"
        }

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
            det["action"] = self.class_map.get(idx, "unknown")

        for det in detections:
            if "action" not in det:
                det["action"] = "unknown"

        return detections


# ---------------------------
# Main Integration
# ---------------------------
def main():
    cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    # Initialize modules
    pipeline = PerceptionPipeline(device="cuda")
    rule_engine = RuleEngine()
    decision_manager = DecisionManager()
    simulator = DroneSimulator2D(width=640, height=480)
    logger = IntelligentLogger()   # 🔹 Phase 5 Logger

    prev_time = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.resize(frame, (640, 480))

            # ----------------- Perception -----------------
            detections, results = pipeline.detector.track(frame)
            detections = pipeline.predict_actions(frame, detections)

            annotated_frame = results.plot()

            for det in detections:
                x1, y1, x2, y2 = map(int, det["bbox"])
                label = f"ID {det['track_id']} {det['action']}"
                cv2.putText(
                    annotated_frame,
                    label,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    1
                )

            # ----------------- Scene Reasoning -----------------
            scene_state = rule_engine.build_scene_state(detections)

            # ----------------- Behavior Selection -----------------
            decision = decision_manager.select_behavior(scene_state)

            behavior_to_command = {
                "PATROL": "MOVE_FORWARD",
                "OBSERVE": "SLOW_APPROACH",
                "ALERT": "INCREASE_ALTITUDE"
            }

            motion_command = behavior_to_command.get(
                decision["behavior_name"],
                "MOVE_FORWARD"
            )

            # ----------------- Logging -----------------
            logger.log(scene_state, decision, motion_command)

            # ----------------- Simulator Update -----------------
            simulator.set_command(motion_command)
            simulator.update()
            sim_canvas = simulator.render()

            # ----------------- Overlay Info on Camera -----------------
            cv2.putText(
                annotated_frame,
                f"Scene: {scene_state.scene_type}",
                (10, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2
            )

            cv2.putText(
                annotated_frame,
                f"Behavior: {decision['behavior_name']}",
                (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2
            )

            # FPS
            curr_time = time.time()
            fps = 1 / (curr_time - prev_time) if prev_time else 0
            prev_time = curr_time

            cv2.putText(
                annotated_frame,
                f"FPS: {fps:.2f}",
                (10, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            # ----------------- Combine Split View -----------------
            combined = np.hstack((annotated_frame, sim_canvas))

            cv2.imshow("Drone Detection + Simulation", combined)

            key = cv2.waitKey(30) & 0xFF
            if key == ord('q'):
                break

    finally:
        # 🔹 Save session automatically on exit
        logger.save()

        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()