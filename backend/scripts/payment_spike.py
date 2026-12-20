"""Rights402 Day 1 payment spike (Stellar testnet only).

Creates/funds three testnet accounts via Friendbot (agent, creator,
facilitator), then attempts one 0.1 XLM payment through x402:

    agent --HTTP GET /paid-asset--> 402 Payment Required
    agent pays 0.1 XLM to creator via x402-stellar (self-run facilitator)
    server verifies + settles on Stellar testnet, returns the asset

If x402 blocks, falls back to a direct Stellar testnet payment with a
licence ID in the memo, verified via Horizon. Either way the transaction
hash is printed. Secret keys are written only to backend/.env (gitignored)
and are never printed.

Usage:
    cd backend && source .venv/bin/activate
    python scripts/payment_spike.py
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI
from stellar_sdk import (
    Asset,
    Keypair,
    Network,
    Server,
    SorobanServer,
    TransactionBuilder,
)

def _sanitize_no_proxy() -> None:
    """Some shells export bracketed IPv6 entries in NO_PROXY that httpx
    cannot parse. Drop those entries; localhost bypass still works."""
    for var in ("NO_PROXY", "no_proxy"):
        value = os.environ.get(var)
        if value:
            kept = [e for e in value.split(",") if "[" not in e]
            os.environ[var] = ",".join(kept)


_sanitize_no_proxy()

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"
HORIZON_URL = os.environ.get("HORIZON_URL", "https://horizon-testnet.stellar.org")
FRIENDBOT_URL = os.environ.get("FRIENDBOT_URL", "https://friendbot.stellar.org")
RPC_URL = os.environ.get("SOROBAN_RPC_URL", "https://soroban-testnet.stellar.org")
PASSPHRASE = Network.TESTNET_NETWORK_PASSPHRASE
NATIVE_SAC = Asset.native().contract_id(PASSPHRASE)  # XLM as SEP-41 contract
AMOUNT_STROOPS = 1_000_000  # 0.1 XLM (7 decimals)
LICENCE_ID = "receipt_spike_001"
SPIKE_PORT = 8010


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()
    return env


def save_env(env: dict[str, str]) -> None:
    lines = [
        "# Rights402 backend secrets — testnet only, never commit this file.",
        f"STELLAR_NETWORK={env.get('STELLAR_NETWORK', 'stellar-testnet')}",
        f"PAYMENT_ASSET={env.get('PAYMENT_ASSET', 'XLM')}",
        f"HORIZON_URL={HORIZON_URL}",
        f"FRIENDBOT_URL={FRIENDBOT_URL}",
        f"SOROBAN_RPC_URL={RPC_URL}",
    ]
    for role in ("AGENT", "CREATOR", "FACILITATOR"):
        lines.append(f"{role}_PUBLIC_KEY={env.get(role + '_PUBLIC_KEY', '')}")
        lines.append(f"{role}_SECRET_KEY={env.get(role + '_SECRET_KEY', '')}")
    ENV_PATH.write_text("\n".join(lines) + "\n")
    ENV_PATH.chmod(0o600)


def ensure_keypairs(env: dict[str, str]) -> dict[str, Keypair]:
    keypairs: dict[str, Keypair] = {}
    changed = False
    for role in ("AGENT", "CREATOR", "FACILITATOR"):
        secret = env.get(f"{role}_SECRET_KEY", "")
        if secret:
            keypairs[role] = Keypair.from_secret(secret)
        else:
            keypairs[role] = Keypair.random()
            env[f"{role}_SECRET_KEY"] = keypairs[role].secret
            env[f"{role}_PUBLIC_KEY"] = keypairs[role].public_key
            changed = True
    if changed or not ENV_PATH.exists():
        save_env(env)
    return keypairs


def ensure_funded(public_key: str, label: str) -> None:
    with httpx.Client(timeout=60) as http:
        account = http.get(f"{HORIZON_URL}/accounts/{public_key}")
        if account.status_code == 200:
            print(f"  {label}: already funded ({public_key})")
            return
        response = http.get(FRIENDBOT_URL, params={"addr": public_key})
        response.raise_for_status()
        print(f"  {label}: funded via Friendbot ({public_key})")


def verify_on_horizon(tx_hash: str) -> dict:
    with httpx.Client(timeout=60) as http:
        for _ in range(15):
            response = http.get(f"{HORIZON_URL}/transactions/{tx_hash}")
            if response.status_code == 200:
                return response.json()
            time.sleep(2)
    raise RuntimeError(f"Transaction {tx_hash} not visible on Horizon yet")


def run_x402_spike(keypairs: dict[str, Keypair]) -> str:
    """Pay 0.1 XLM for a paid route through x402. Returns the tx hash."""
    from x402_stellar import (
        ExactStellarClient,
        ExactStellarFacilitator,
        PaymentMiddleware,
        PaidRoute,
        X402Client,
        read_payment_response,
    )

    facilitator = ExactStellarFacilitator(
        keypairs["FACILITATOR"],
        SorobanServer(RPC_URL),
        assets=[NATIVE_SAC],
    )

    app = FastAPI(title="Rights402 paid-asset spike")
    app.add_middleware(
        PaymentMiddleware,
        routes={
            "GET /paid-asset": PaidRoute(
                pay_to=keypairs["CREATOR"].public_key,
                amount=AMOUNT_STROOPS,
                asset=NATIVE_SAC,
                description="Licence for asset_001 (spike)",
            )
        },
        facilitator=facilitator,
    )

    @app.get("/paid-asset")
    def paid_asset() -> dict:
        return {"asset_id": "asset_001", "licence_id": LICENCE_ID, "delivered": True}

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=SPIKE_PORT, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(50):
            if server.started:
                break
            time.sleep(0.2)

        scheme = ExactStellarClient(
            keypairs["AGENT"],
            SorobanServer(RPC_URL),
            allowed_assets=[NATIVE_SAC],
        )
        paying_http = httpx.Client(timeout=120)
        with X402Client(scheme, http=paying_http) as http:
            response = http.get(f"http://127.0.0.1:{SPIKE_PORT}/paid-asset")
        print(f"  Paid route response: {response.status_code} {response.text}")
        response.raise_for_status()
        settlement = read_payment_response(response) or {}
        print(f"  Settlement: {settlement}")
        tx_hash = (
            settlement.get("transaction")
            or settlement.get("txHash")
            or settlement.get("hash")
        )
        if not tx_hash:
            raise RuntimeError(f"No transaction hash in settlement: {settlement}")
        return tx_hash
    finally:
        server.should_exit = True
        thread.join(timeout=10)


def run_direct_fallback(keypairs: dict[str, Keypair]) -> str:
    """Direct testnet payment agent -> creator, licence ID in memo."""
    server = Server(HORIZON_URL)
    agent = keypairs["AGENT"]
    account = server.load_account(agent.public_key)
    tx = (
        TransactionBuilder(account, PASSPHRASE, base_fee=100)
        .add_text_memo(LICENCE_ID)
        .append_payment_op(
            destination=keypairs["CREATOR"].public_key,
            asset=Asset.native(),
            amount="0.1",
        )
        .set_timeout(60)
        .build()
    )
    tx.sign(agent)
    result = server.submit_transaction(tx)
    return result["hash"]


def main() -> int:
    print("Rights402 payment spike — Stellar testnet, 0.1 XLM")
    env = load_env()
    keypairs = ensure_keypairs(env)
    print("Accounts (public keys only; secrets stay in backend/.env):")
    for role in ("AGENT", "CREATOR", "FACILITATOR"):
        ensure_funded(keypairs[role].public_key, role.lower())

    path = "x402"
    try:
        print("Attempting x402 payment (agent pays creator for /paid-asset)...")
        tx_hash = run_x402_spike(keypairs)
    except Exception as exc:  # noqa: BLE001 - spike: report and fall back
        print(f"  x402 path blocked: {type(exc).__name__}: {exc}")
        print("Falling back to direct testnet payment with licence ID in memo...")
        path = "direct-fallback"
        tx_hash = run_direct_fallback(keypairs)

    record = verify_on_horizon(tx_hash)
    print(f"\nPayment path that succeeded: {path}")
    print(f"Transaction hash: {tx_hash}")
    print(f"Successful on Horizon: {record.get('successful')}")
    print(f"Ledger: {record.get('ledger')}")
    print(f"Explorer: https://stellar.expert/explorer/testnet/tx/{tx_hash}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
