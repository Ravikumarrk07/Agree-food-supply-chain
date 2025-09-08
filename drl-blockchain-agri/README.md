# DRL + Blockchain Agri-Food Supply Chain (Starter)

A minimal, **end-to-end** starter for your major project:
- **RL agent** (Gymnasium + Stable-Baselines3 PPO) learns inventory/dispatch decisions in a **perishable** single-product chain.
- **FastAPI** exposes endpoints to ingest (simulated) sensor data and trigger RL decisions.
- **Ethereum (Hardhat)** smart contract records immutable product-batch events (create, transfer, quality update, sensor-hash).

> Open this folder in VS Code and follow the steps below. You can extend each part as you iterate.

---

## 0) Prerequisites

- Python 3.10+
- Node.js 18+ and npm
- VS Code with Python and Solidity extensions
- (Optional) Docker if you want to run IPFS/postgres later

---

## 1) Create & activate Python venv

```bash
cd drl-blockchain-agri
python -m venv .venv
# Windows PowerShell
. .venv/Scripts/Activate.ps1
# macOS/Linux
source .venv/bin/activate
```

---

## 2) Install Python deps

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3) Set up the blockchain workspace

```bash
cd blockchain
npm install
npx hardhat compile
npx hardhat node
```
In a new terminal (while the node runs):
```bash
npx hardhat run scripts/deploy.js --network localhost
```
Copy the deployed contract address printed in the console into **.env** (see below).

---

## 4) Configure environment variables

Copy the example and edit:
```bash
cp .env.example .env
```
- `RPC_URL` — e.g., `http://127.0.0.1:8545`
- `PRIVATE_KEY` — one of the test accounts shown by `hardhat node`
- `CONTRACT_ADDRESS` — from the deploy step

---

## 5) Start the API

```bash
cd api
uvicorn main:app --reload --port 8000
```

Endpoints to try (use curl or any REST client):
- `POST /sensor` — send a (simulated) sensor reading; stored off-chain and hashed to chain.
- `POST /decision` — ask the RL policy to take an action for the current state; logs to chain.
- `GET  /trace/{batch_id}` — query traceability info from chain.

---

## 6) Train the RL agent (baseline PPO)

```bash
cd rl
python train.py
```
This will create `models/ppo_agri.zip`. The API loads it automatically if present.

---

## 7) Suggested extensions (for report + demo)

- Add multi-node chain (Farm → Processor → Distributor → Retailer) with capacities and delays.
- Add perishability **age buckets** and cold-chain temperature penalties.
- Replace synthetic demand with a dataset or your own CSV of hourly/daily demand.
- Integrate **IPFS** for raw sensor logs and **store hashes** on-chain (already scaffolded).
- Build a small React dashboard to display contract events & KPIs (through the API).

---

## Repo layout

```
drl-blockchain-agri/
├─ README.md
├─ requirements.txt
├─ .env.example
├─ rl/
│  ├─ envs/agri_env.py
│  └─ train.py
├─ api/
│  └─ main.py
├─ blockchain/
│  ├─ hardhat.config.js
│  ├─ package.json
│  ├─ contracts/AgriTrack.sol
│  ├─ scripts/deploy.js
│  └─ test/AgriTrack.t.js
└─ data/
   └─ sample_demand.csv
```

---

## Milestones you can copy into your project journal

1. **Baseline simulator** (single product, perishability, stockouts/spoilage costs).
2. **PPO training** until stable reward; compare with fixed policy (e.g., order-up-to).
3. **On-chain events** recorded for every batch transfer & quality update.
4. **Sensor → hash → chain** path proven with sample CSV or random generator.
5. **Dashboard** (optional): trace by `batchId`, chart spoilage vs. stockouts.

Good luck — and have fun!
