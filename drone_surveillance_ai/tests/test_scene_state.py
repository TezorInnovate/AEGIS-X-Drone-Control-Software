from reasoning.scene_state import SceneState
import time

state = SceneState(timestamp=time.time())
state.num_people = 5
state.action_counts = {"walking": 3, "standing": 2}
state.dominant_action = "walking"
state.average_distance = 120.5
state.threat_score = 0.2
state.scene_type = "NORMAL"

print(state.to_dict())