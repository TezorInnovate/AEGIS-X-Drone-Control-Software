class SceneState:
    def __init__(self, timestamp):
        self.timestamp = timestamp
        self.num_people = 0
        self.action_counts = {}
        self.dominant_action = None
        self.average_distance = 0.0
        self.threat_score = 0.0
        self.scene_type = "UNKNOWN"

    def to_dict(self):
        return {
            "timestamp": self.timestamp,
            "num_people": self.num_people,
            "action_counts": self.action_counts,
            "dominant_action": self.dominant_action,
            "average_distance": self.average_distance,
            "threat_score": self.threat_score,
            "scene_type": self.scene_type
        }