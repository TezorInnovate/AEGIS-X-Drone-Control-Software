from drone_logs.logger import DroneLogger
from reasoning.scene_state import SceneState
import time

logger = DroneLogger()

dummy_state = SceneState(time.time())
dummy_state.num_people = 3
dummy_state.action_counts = {"walking":2, "standing":1}
dummy_state.dominant_action = "walking"
dummy_state.average_distance = 150
dummy_state.threat_score = 0.2
dummy_state.scene_type = "SOCIAL"

decision = {"behavior_name": "OBSERVE"}
motion_command = "SLOW_APPROACH"

logger.log(dummy_state, decision, motion_command)
logger.save()