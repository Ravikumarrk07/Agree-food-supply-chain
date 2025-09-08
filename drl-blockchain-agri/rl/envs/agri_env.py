import numpy as np
import gymnasium as gym
from gymnasium import spaces
from dataclasses import dataclass

@dataclass
class EnvConfig:
    max_inventory: int = 500
    max_order: int = 100
    shelf_life: int = 5           # days (age buckets 0..shelf_life-1)
    holding_cost: float = 0.2
    spoilage_cost: float = 2.0
    stockout_cost: float = 3.0
    sell_price: float = 5.0
    lead_time: int = 1            # simple one-day delay
    demand_mu: float = 60.0
    demand_sigma: float = 15.0
    episode_len: int = 200
    seed: int = 42

class AgriPerishEnv(gym.Env):
    """
    Minimal perishable-inventory environment (single echelon, daily steps).
    State:
      - Inventory age buckets (length = shelf_life)
      - Lead-time pipeline (incoming order arriving next day)
      - Demand forecast mean (here: fixed or could be time-varying feature)

    Action (Discrete): order quantity in [0..max_order]
    Reward: revenue - holding - spoilage - stockout
    """
    metadata = {"render_modes": []}

    def __init__(self, config: EnvConfig = EnvConfig()):
        super().__init__()
        self.cfg = config
        self.rng = np.random.default_rng(self.cfg.seed)

        self.action_space = spaces.Discrete(self.cfg.max_order + 1)

        high = np.array(
            [self.cfg.max_inventory] * self.cfg.shelf_life + [self.cfg.max_order] + [1000.0],
            dtype=np.float32,
        )
        self.observation_space = spaces.Box(
            low=0.0, high=high, shape=(len(high),), dtype=np.float32
        )

        self.reset(seed=self.cfg.seed)

    def _obs(self):
        inv = self.inventory.astype(np.float32)
        return np.concatenate([inv, np.array([self.incoming_order], dtype=np.float32), np.array([self.cfg.demand_mu], dtype=np.float32)])

    def reset(self, *, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self.t = 0
        self.inventory = np.zeros(self.cfg.shelf_life, dtype=np.int32)
        self.inventory[0] = min(50, self.cfg.max_inventory)
        self.incoming_order = 0
        obs = self._obs()
        return obs, {}

    def step(self, action: int):
        action = int(max(0, min(action, self.cfg.max_order)))

        demand = max(0, int(self.rng.normal(self.cfg.demand_mu, self.cfg.demand_sigma)))

        sales = 0
        remaining = demand
        for age in range(self.cfg.shelf_life-1, -1, -1):
            take = min(remaining, int(self.inventory[age]))
            self.inventory[age] -= take
            sales += take
            remaining -= take
            if remaining == 0:
                break

        spoiled = int(self.inventory[-1])

        self.inventory[1:] = self.inventory[:-1]
        self.inventory[0] = 0

        arrivals = int(self.incoming_order)
        space = self.cfg.max_inventory - int(self.inventory.sum())
        placed = min(space, arrivals)
        self.inventory[0] += placed

        self.incoming_order = action

        revenue = sales * self.cfg.sell_price
        holding = self.cfg.holding_cost * int(self.inventory.sum())
        spoilage = self.cfg.spoilage_cost * spoiled
        stockout = self.cfg.stockout_cost * max(0, demand - sales)
        reward = float(revenue - holding - spoilage - stockout)

        self.t += 1
        terminated = (self.t >= self.cfg.episode_len)
        truncated = False
        obs = self._obs()
        info = {
            "demand": demand,
            "sales": sales,
            "spoiled": spoiled,
            "stockout": max(0, demand - sales),
            "reward": reward,
        }
        return obs, reward, terminated, truncated, info
