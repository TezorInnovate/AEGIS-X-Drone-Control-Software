import json
import os
from collections import defaultdict


class SessionAnalyzer:
    def __init__(self, log_file_path):
        self.log_file_path = log_file_path
        self.events = self.load_log()

    # ----------------------------
    # Load session file
    # ----------------------------
    def load_log(self):
        if not os.path.exists(self.log_file_path):
            raise FileNotFoundError("Log file not found")

        with open(self.log_file_path, "r") as f:
            return json.load(f)

    # ----------------------------
    # Compute analytics
    # ----------------------------
    def analyze(self):

        if not self.events:
            return {}

        total_duration = 0
        threat_duration = 0
        longest_threat = 0
        threat_events = 0

        scene_distribution = defaultdict(float)
        behavior_distribution = defaultdict(float)

        for event in self.events:
            duration = event["duration"]
            total_duration += duration

            scene_distribution[event["scene_type"]] += duration
            behavior_distribution[event["behavior"]] += duration

            if event["scene_type"] == "THREAT":
                threat_duration += duration
                threat_events += 1
                if duration > longest_threat:
                    longest_threat = duration

        threat_percentage = (
            (threat_duration / total_duration) * 100
            if total_duration > 0 else 0
        )

        avg_threat_duration = (
            (threat_duration / threat_events)
            if threat_events > 0 else 0
        )

        # Risk Index (custom metric)
        risk_index = (
            (threat_percentage * 0.6) +
            (avg_threat_duration * 0.4)
        )

        summary = {
            "total_session_duration": round(total_duration, 2),
            "threat_duration": round(threat_duration, 2),
            "threat_percentage": round(threat_percentage, 2),
            "average_threat_duration": round(avg_threat_duration, 2),
            "longest_threat_event": round(longest_threat, 2),
            "scene_distribution": dict(scene_distribution),
            "behavior_distribution": dict(behavior_distribution),
            "risk_index": round(risk_index, 2)
        }

        return summary

    # ----------------------------
    # Print report
    # ----------------------------
    def print_report(self, summary):

        print("\n========== SESSION INTELLIGENCE REPORT ==========\n")
        print(f"Total Duration: {summary['total_session_duration']} sec")
        print(f"Threat Duration: {summary['threat_duration']} sec")
        print(f"Threat %: {summary['threat_percentage']}%")
        print(f"Avg Threat Duration: {summary['average_threat_duration']} sec")
        print(f"Longest Threat: {summary['longest_threat_event']} sec")
        print(f"Risk Index: {summary['risk_index']}")
        print("\nScene Distribution (by duration):")
        for k, v in summary["scene_distribution"].items():
            print(f"  {k}: {round(v,2)} sec")
        print("\nBehavior Distribution (by duration):")
        for k, v in summary["behavior_distribution"].items():
            print(f"  {k}: {round(v,2)} sec")
        print("\n=================================================\n")

        # ----------------------------
    # Save summary JSON
    # ----------------------------
    def save_summary_json(self, summary, output_path="analytics_summary.json"):
        with open(output_path, "w") as f:
            json.dump(summary, f, indent=4)

        print(f"[ANALYTICS] Summary saved to {output_path}")


    # ----------------------------
    # Export events as CSV
    # ----------------------------
    def export_events_csv(self, output_path="events_dataset.csv"):
        import csv

        if not self.events:
            print("No events to export.")
            return

        keys = self.events[0].keys()

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(self.events)

        print(f"[ANALYTICS] CSV exported to {output_path}")


    # ----------------------------
    # Extract threat timeline
    # ----------------------------
    def extract_threat_timeline(self):

        threat_segments = []

        for event in self.events:
            if event["scene_type"] == "THREAT":
                threat_segments.append({
                    "start_time": event["start_time"],
                    "end_time": event["end_time"],
                    "duration": event["duration"],
                    "max_threat_score": event["max_threat_score"]
                })

        return threat_segments