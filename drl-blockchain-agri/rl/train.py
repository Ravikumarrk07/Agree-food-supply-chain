from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv
import os
from envs.agri_env import AgriPerishEnv, EnvConfig

def make_env():
    return AgriPerishEnv(EnvConfig())

if __name__ == "__main__":
    env = DummyVecEnv([make_env])
    model = PPO("MlpPolicy", env, verbose=1)
    model.learn(total_timesteps=50000)
    os.makedirs("models", exist_ok=True)
    model.save("models/ppo_agri")
    print("Saved to models/ppo_agri.zip")
