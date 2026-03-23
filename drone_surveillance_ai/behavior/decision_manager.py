from behavior.behaviors import PatrolBehavior, ObserveBehavior, AlertBehavior


class DecisionManager:

    def __init__(self):
        self.patrol = PatrolBehavior()
        self.observe = ObserveBehavior()
        self.alert = AlertBehavior()

    def select_behavior(self, scene_state):

        if scene_state.scene_type == "THREAT":
            return self.alert.execute(scene_state)

        elif scene_state.scene_type == "SOCIAL":
            return self.observe.execute(scene_state)

        else:
            return self.patrol.execute(scene_state)