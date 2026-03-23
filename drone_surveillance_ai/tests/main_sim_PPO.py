import cv2
import time
import torch
import numpy as np
import pandas as pd

from perception.detector import ObjectDetector
from perception.action_model import ActionClassifier
from torchvision import transforms

from simulator.simulator import DroneSimulator2D

# Remove RuleEngine + DecisionManager
from rl_env.drone_env import DroneSurveillanceEnv
from stable_baselines3 import PPO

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
# Map PPO action to motion
# ---------------------------
ACTION_MAP = {0: "PATROL", 1: "OBSERVE", 2: "ALERT"}


def extract_state_vector(detections):
    num_people = len(detections)
    threat_score = np.mean([det.get("threat_score", 0.0) for det in detections]) if detections else 0.0
    # Dominant action
    actions = [det.get("action","unknown") for det in detections]
    dominant_action = max(set(actions), key=actions.count) if actions else "unknown"
    action_encoding = {"standing":0,"walking":1,"talking":2,"fighting":3,"unknown":0}
    dominant_action_encoded = action_encoding.get(dominant_action,0)
    # Scene type
    scene_encoding = {"NORMAL":0,"SOCIAL":1,"THREAT":2}
    # Simple scene inference for PPO input
    scene_type = "NORMAL"
    if threat_score > 0.8:
        scene_type = "THREAT"
    elif any(a in ["talking","walking"] for a in actions):
        scene_type = "SOCIAL"
    scene_type_encoded = scene_encoding.get(scene_type,0)
    # Average distance
    avg_distance = np.mean([det.get("average_distance",100.0) for det in detections]) if detections else 100.0

    return np.array([num_people, threat_score, dominant_action_encoded, scene_type_encoded, avg_distance], dtype=np.float32)


# ---------------------------
# Main Integration with PPO
# ---------------------------
def main():
    cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    pipeline = PerceptionPipeline(device="cuda")
    simulator = DroneSimulator2D(width=640, height=480)

    prev_time = 0

    # Load trained PPO agent
    model = PPO.load("ppo_drone_agent")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (640,480))  # ensure consistent size

        # ----------------- Perception -----------------
        detections, results = pipeline.detector.track(frame)
        detections = pipeline.predict_actions(frame, detections)

        # Overlay bounding boxes and labels on camera frame
        annotated_frame = results.plot()
        for det in detections:
            x1, y1, x2, y2 = map(int, det["bbox"])
            label = f"ID {det['track_id']} {det['action']}"
            cv2.putText(annotated_frame, label, (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 1)

        # ----------------- PPO Decision -----------------
        state_vector = extract_state_vector(detections)
        action, _ = model.predict(state_vector, deterministic=True)
        motion_command = ACTION_MAP.get(action, "PATROL")
        simulator.set_command(motion_command)
        simulator.update()
        sim_canvas = simulator.render()

        # Display scene & behavior on annotated camera frame
        cv2.putText(annotated_frame, f"Behavior: {motion_command}", (10,40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255),2)

        # FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if prev_time else 0
        prev_time = curr_time
        cv2.putText(annotated_frame, f"FPS: {fps:.2f}", (10,70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0),2)

        # ----------------- Combine Views -----------------
        combined = np.hstack((annotated_frame, sim_canvas))

        cv2.imshow("Drone Detection + PPO Simulation", combined)

        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()