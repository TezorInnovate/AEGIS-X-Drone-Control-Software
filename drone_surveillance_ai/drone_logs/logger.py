import json
import os
import time
from datetime import datetime


class IntelligentLogger:
    def __init__(self, save_path="logs"):
        self.save_path = save_path
        os.makedirs(self.save_path, exist_ok=True)

        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.file_path = os.path.join(
            self.save_path,
            f"session_{timestamp_str}.json"
        )

        self.events = []

        # Active event tracking
        self.active_event = None

    # ---------------------------------------
    # Start new event
    # ---------------------------------------
    def start_event(self, scene_state, behavior_name, motion_command):
        self.active_event = {
            "scene_type": scene_state.scene_type,
            "behavior": behavior_name,
            "motion_command": motion_command,
            "start_time": scene_state.timestamp,
            "end_time": None,
            "duration": None,
            "max_threat_score": scene_state.threat_score,
            "num_people_start": scene_state.num_people
        }

    # ---------------------------------------
    # Close current event
    # ---------------------------------------
    def close_event(self, scene_state):
        if self.active_event is None:
            return

        self.active_event["end_time"] = scene_state.timestamp
        self.active_event["duration"] = (
            self.active_event["end_time"] -
            self.active_event["start_time"]
        )

        self.events.append(self.active_event)
        self.active_event = None

    # ---------------------------------------
    # Main logging function
    # ---------------------------------------
    def log(self, scene_state, decision, motion_command):

        behavior_name = decision["behavior_name"]

        # If no active event → start one
        if self.active_event is None:
            self.start_event(scene_state, behavior_name, motion_command)
            return

        # Update max threat during event
        if scene_state.threat_score > self.active_event["max_threat_score"]:
            self.active_event["max_threat_score"] = scene_state.threat_score

        # If scene or behavior changes → close & start new
        if (
            scene_state.scene_type != self.active_event["scene_type"] or
            behavior_name != self.active_event["behavior"]
        ):
            self.close_event(scene_state)
            self.start_event(scene_state, behavior_name, motion_command)

    # ---------------------------------------
    # Save session
    # ---------------------------------------
    def save(self):

        # Close last active event if exists
        if self.active_event is not None:
            self.active_event["end_time"] = time.time()
            self.active_event["duration"] = (
                self.active_event["end_time"] -
                self.active_event["start_time"]
            )
            self.events.append(self.active_event)

        with open(self.file_path, "w") as f:
            json.dump(self.events, f, indent=4)

        print(f"[DURATION LOGGER] Saved {len(self.events)} summarized events")
        print(f"[DURATION LOGGER] File: {self.file_path}")