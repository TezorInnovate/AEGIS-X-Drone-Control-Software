from collections import Counter
from reasoning.scene_state import SceneState
import time
import math


class RuleEngine:

    def build_scene_state(self, detections):

        state = SceneState(timestamp=time.time())

        # -------------------------
        # Basic Metrics
        # -------------------------
        state.num_people = len(detections)

        actions = [det["action"] for det in detections if "action" in det]
        action_counter = Counter(actions)
        state.action_counts = dict(action_counter)

        if action_counter:
            state.dominant_action = action_counter.most_common(1)[0][0]
        else:
            state.dominant_action = None

        state.average_distance = self.compute_average_distance(detections)

        # -------------------------
        # Threat Assessment
        # -------------------------
        state.threat_score = self.compute_threat_score(state)

        # -------------------------
        # Scene Classification
        # -------------------------
        state.scene_type = self.classify_scene(state.threat_score)

        return state


    def compute_average_distance(self, detections):

        if len(detections) < 2:
            return 0.0

        centroids = []

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            centroids.append((cx, cy))

        total_distance = 0.0
        count = 0

        for i in range(len(centroids)):
            for j in range(i + 1, len(centroids)):
                dx = centroids[i][0] - centroids[j][0]
                dy = centroids[i][1] - centroids[j][1]
                dist = math.sqrt(dx**2 + dy**2)

                total_distance += dist
                count += 1

        if count == 0:
            return 0.0

        return total_distance / count


    def compute_threat_score(self, state):

        threat_score = 0.0

        # Action-based risk
        action_risk_map = {
            "standing": 0.0,
            "walking": 0.05,
            "talking": 0.1,
            "fighting": 0.6
        }

        for action, count in state.action_counts.items():
            threat_score += action_risk_map.get(action, 0.0) * count

        # Normalize action effect
        if state.num_people > 0:
            threat_score /= state.num_people

        # Distance-based risk
        if state.average_distance < 80:
            threat_score += 0.4
        elif state.average_distance < 150:
            threat_score += 0.2

        # Crowd density risk
        if state.num_people >= 5:
            threat_score += 0.1

        return min(threat_score, 1.0)


    def classify_scene(self, threat_score):

        if threat_score < 0.15:
            return "NORMAL"
        elif threat_score < 0.6:
            return "SOCIAL"
        else:
            return "THREAT"