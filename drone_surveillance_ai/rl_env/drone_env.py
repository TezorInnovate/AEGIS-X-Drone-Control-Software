import gym
from gym import spaces
import numpy as np
import random
import time


class DroneSurveillanceEnv(gym.Env):
    """
    Custom RL environment for drone surveillance.
    Observation: [num_people, threat_score, dominant_action_encoded, scene_type_encoded, average_distance]
    Actions: 0=PATROL, 1=OBSERVE, 2=ALERT
    """
    metadata = {'render.modes': ['human']}

    def __init__(self, session_events=None):
        super(DroneSurveillanceEnv, self).__init__()

        # Action space: 0-PATROL, 1-OBSERVE, 2-ALERT
        self.action_space = spaces.Discrete(3)

        # Observation space: 5-dimensional state vector
        self.observation_space = spaces.Box(
            low=np.array([0, 0.0, 0, 0, 0.0]),
            high=np.array([10, 1.0, 3, 2, 1000.0]),
            dtype=np.float32
        )

        # Use provided events as simulation steps
        self.session_events = session_events
        self.current_step = 0
        self.done = False

        # Map dominant action to integer
        self.action_encoding = {
            "standing": 0,
            "walking": 1,
            "talking": 2,
            "fighting": 3,
            "unknown": 0
        }

        # Map scene_type to integer
        self.scene_encoding = {
            "NORMAL": 0,
            "SOCIAL": 1,
            "THREAT": 2
        }

    def reset(self):
        self.current_step = 0
        self.done = False

        if self.session_events is None:
            # Random simulation if no events provided
            obs = self._random_state()
        else:
            obs = self._get_state_from_event(self.session_events[self.current_step])
        return np.array(obs, dtype=np.float32)

    def _random_state(self):
        num_people = random.randint(0, 8)
        threat_score = round(random.random(), 3)
        dominant_action_encoded = random.randint(0, 3)
        scene_type_encoded = random.randint(0, 2)
        average_distance = random.uniform(50.0, 500.0)
        return [num_people, threat_score, dominant_action_encoded, scene_type_encoded, average_distance]

    def _get_state_from_event(self, event):
        num_people = event.get("num_people", 1)
        threat_score = event.get("threat_score", 0.0)
        dominant_action = event.get("dominant_action", "unknown")
        scene_type = event.get("scene_type", "NORMAL")
        average_distance = event.get("average_distance", 100.0)

        return [
            num_people,
            threat_score,
            self.action_encoding.get(dominant_action, 0),
            self.scene_encoding.get(scene_type, 0),
            average_distance
        ]

    def step(self, action):
        # Determine reward
        reward = 0.0
        state = self._get_state_from_event(
            self.session_events[self.current_step]
        ) if self.session_events else self._random_state()

        scene_type_encoded = state[3]

        # Reward logic
        # 0=PATROL,1=OBSERVE,2=ALERT
        if scene_type_encoded == 0:  # NORMAL
            reward = 1 if action == 0 else -0.01
        elif scene_type_encoded == 1:  # SOCIAL
            reward = 1 if action == 1 else -0.01
        elif scene_type_encoded == 2:  # THREAT
            reward = 2 if action == 2 else -2

        # Next step
        self.current_step += 1
        if self.session_events and self.current_step >= len(self.session_events):
            self.done = True
        elif not self.session_events:
            self.done = self.current_step >= 50  # arbitrary episode length

        # Next state
        if self.done:
            next_state = np.zeros(5, dtype=np.float32)
        else:
            next_state = self._get_state_from_event(
                self.session_events[self.current_step]
            ) if self.session_events else self._random_state()

        info = {"scene_type": scene_type_encoded}

        return np.array(next_state, dtype=np.float32), reward, self.done, info

    def render(self, mode='human'):
        pass  # Optional for visualization

    def close(self):
        pass