from reasoning.rule_engine import RuleEngine

detections = [
    {"track_id": 1, "bbox": [0,0,100,100], "action": "walking"},
    {"track_id": 2, "bbox": [200,0,300,100], "action": "walking"},
    {"track_id": 3, "bbox": [400,0,500,100], "action": "standing"},
]

engine = RuleEngine()
state = engine.build_basic_state(detections)

print(state.to_dict())