from analytics.session_analyzer import SessionAnalyzer

log_path = "logs/session_20260305_012757.json"

analyzer = SessionAnalyzer(log_path)
summary = analyzer.analyze()

analyzer.print_report(summary)

# Save structured outputs
analyzer.save_summary_json(summary, "session_summary.json")
analyzer.export_events_csv("session_events.csv")

threat_timeline = analyzer.extract_threat_timeline()
print("\nThreat Segments:")
for segment in threat_timeline:
    print(segment)