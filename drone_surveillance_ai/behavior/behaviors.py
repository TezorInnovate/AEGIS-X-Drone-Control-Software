class BaseBehavior:
    def execute(self, scene_state):
        raise NotImplementedError


class PatrolBehavior(BaseBehavior):
    def execute(self, scene_state):
        return {
            "behavior_name": "PATROL",
            "motion_command": "MOVE_FORWARD",
            "priority": 1
        }


class ObserveBehavior(BaseBehavior):
    def execute(self, scene_state):
        return {
            "behavior_name": "OBSERVE",
            "motion_command": "SLOW_APPROACH",
            "priority": 2
        }


class AlertBehavior(BaseBehavior):
    def execute(self, scene_state):
        return {
            "behavior_name": "ALERT",
            "motion_command": "INCREASE_ALTITUDE",
            "priority": 3
        }