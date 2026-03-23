from reasoning.rule_engine import RuleEngine

# Test scenario 1: Normal
detections1 = [
    {"track_id": 1, "bbox": [0,0,100,100], "action": "standing"},
    {"track_id": 2, "bbox": [300,0,400,100], "action": "walking"},
]

# Test scenario 2: Social crowd
detections2 = [
    {"track_id": 1, "bbox": [0,0,100,100], "action": "talking"},
    {"track_id": 2, "bbox": [80,0,180,100], "action": "talking"},
    {"track_id": 3, "bbox": [160,0,260,100], "action": "walking"},
    {"track_id": 4, "bbox": [240,0,340,100], "action": "standing"},
    {"track_id": 5, "bbox": [320,0,420,100], "action": "walking"},
]

# Test scenario 3: Threat
detections3 = [
    {"track_id": 1, "bbox": [0,0,100,100], "action": "fighting"},
    {"track_id": 2, "bbox": [50,0,150,100], "action": "fighting"},
]

engine = RuleEngine()

print("NORMAL TEST:", engine.build_scene_state(detections1).to_dict())
print("SOCIAL TEST:", engine.build_scene_state(detections2).to_dict())
print("THREAT TEST:", engine.build_scene_state(detections3).to_dict())