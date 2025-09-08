import os
import json
import hashlib
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from web3 import Web3
from pathlib import Path

# Load env
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

RPC_URL = os.getenv("RPC_URL", "http://127.0.0.1:8545")
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS", "")
IPFS_ADDR = os.getenv("IPFS_ADDR", "/ip4/127.0.0.1/tcp/5001")

# Web3 setup
w3 = Web3(Web3.HTTPProvider(RPC_URL))
if not w3.is_connected():
    raise RuntimeError("Web3 failed to connect. Is the local node running?")

account = w3.eth.account.from_key(PRIVATE_KEY) if PRIVATE_KEY else None

# Contract ABI (loaded from artifacts after compile)
ABI_PATH = Path(__file__).resolve().parents[1] / "blockchain" / "artifacts" / "contracts" / "AgriTrack.sol" / "AgriTrack.json"
if ABI_PATH.exists():
    abi_json = json.loads(ABI_PATH.read_text())
    contract_abi = abi_json.get("abi", [])
else:
    contract_abi = []

contract_addr = Web3.to_checksum_address(CONTRACT_ADDRESS) if CONTRACT_ADDRESS else "0x0000000000000000000000000000000000000000"
contract = w3.eth.contract(address=contract_addr, abi=contract_abi)

# Optional: IPFS (only if daemon is running)
try:
    import ipfshttpclient
    ipfs = ipfshttpclient.connect(IPFS_ADDR)
except Exception:
    ipfs = None

# RL policy (optional load)
from stable_baselines3 import PPO
from rl.envs.agri_env import AgriPerishEnv, EnvConfig
env = AgriPerishEnv(EnvConfig())
model_path = Path(__file__).resolve().parents[1] / "rl" / "models" / "ppo_agri.zip"
policy = PPO.load(str(model_path)) if model_path.exists() else None

app = FastAPI(title="Agri DRL + Blockchain API")

class SensorReading(BaseModel):
    batch_id: str
    temperature_c: float
    humidity: float
    timestamp: str

class DecisionRequest(BaseModel):
    state: Optional[list] = None  # if None, use env._obs()

def _send_tx(fn, *args):
    if not account:
        raise HTTPException(status_code=400, detail="PRIVATE_KEY not configured in .env")
    tx = fn(*args).build_transaction({
        'from': account.address,
        'nonce': w3.eth.get_transaction_count(account.address),
        'gas': 2000000,
        'maxFeePerGas': w3.to_wei('2', 'gwei'),
        'maxPriorityFeePerGas': w3.to_wei('1', 'gwei')
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=account.key)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt.transactionHash.hex()

@app.post("/sensor")
def post_sensor(r: SensorReading):
    """Store sensor JSON locally and (optionally) to IPFS; put hash on-chain."""
    data_dir = Path(__file__).resolve().parents[1] / "data" / "sensor"
    data_dir.mkdir(parents=True, exist_ok=True)
    fname = data_dir / f"{r.batch_id}_{r.timestamp}.json"
    fname.write_text(r.json())

    sha = hashlib.sha256(r.json().encode()).hexdigest()

    ipfs_cid = None
    if ipfs:
        res = ipfs.add(str(fname))
        ipfs_cid = res["Hash"]

    try:
        tx_hash = _send_tx(contract.functions.recordSensorHash, r.batch_id, sha, ipfs_cid or "")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"On-chain error: {str(e)}")

    return {"ok": True, "sha256": sha, "ipfs": ipfs_cid}

@app.post("/decision")
def make_decision(req: DecisionRequest):
    """Call RL policy to choose an order quantity; record to chain as a 'decision' via updateQuality (re-using event)."""
    if policy is None:
        raise HTTPException(status_code=400, detail="RL model not found. Train first (see README step 6).")
    state = req.state if req.state is not None else env._obs().tolist()
    import numpy as np
    action, _ = policy.predict(np.array(state), deterministic=True)
    batch_id = "BATCH-DEMO"
    try:
        tx_hash = _send_tx(contract.functions.updateQuality, batch_id, f"ORDER:{int(action)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"On-chain error: {str(e)}")
    return {"action": int(action)}

@app.get("/trace/{batch_id}")
def trace(batch_id: str):
    """Read current batch info from chain."""
    try:
        data = contract.functions.getBatch(batch_id).call()
        return {"batch": {
            "id": data[0],
            "owner": data[1],
            "qualityNote": data[2],
            "sensorHash": data[3],
            "ipfsCid": data[4],
        }}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Batch not found or ABI not loaded: {str(e)}")
