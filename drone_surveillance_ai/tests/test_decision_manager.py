from behavior.decision_manager import DecisionManager
from reasoning.scene_state import SceneState
import time

dm = DecisionManager()

# NORMAL
state1 = SceneState(time.time())
state1.scene_type = "NORMAL"
print("NORMAL →", dm.select_behavior(state1))

# SOCIAL
state2 = SceneState(time.time())
state2.scene_type = "SOCIAL"
print("SOCIAL →", dm.select_behavior(state2))

# THREAT
state3 = SceneState(time.time())
state3.scene_type = "THREAT"
print("THREAT →", dm.select_behavior(state3))