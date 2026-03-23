import pandas as pd
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from rl_env.drone_env import DroneSurveillanceEnv

# ----------------------------
# Load session CSV dataset
# ----------------------------
csv_file = "session_events.csv"
df = pd.read_csv(csv_file)

# Prepare session events for environment
session_events = df.to_dict(orient='records')

# ----------------------------
# Create environment
# ----------------------------
env = DroneSurveillanceEnv(session_events=session_events)

# Optional: check environment
check_env(env)

# ----------------------------
# Create PPO agent
# ----------------------------
model = PPO(
    "MlpPolicy",
    env,
    verbose=1,
    learning_rate=3e-4,
    batch_size=32,
    n_steps=128,
    gamma=0.99
)

# ----------------------------
# Train agent
# ----------------------------
total_timesteps = 5000  # start small for testing
model.learn(total_timesteps=total_timesteps)

# ----------------------------
# Save trained model
# ----------------------------
model.save("ppo_drone_agent")
print("[RL TRAINING] PPO agent trained and saved as 'ppo_drone_agent'")