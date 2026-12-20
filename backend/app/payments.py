"""x402 payment for a licence (Stellar testnet XLM).

Reuses the proven Day 1 spike flow: an internal paid route is priced at
the chosen asset's licence price and payable to the creator; the agent
wallet pays it through x402 (402 -> pay -> facilitator verify/settle ->
200), and the settlement transaction hash goes into the receipt.

Testnet only. x402-stellar 0.1.0 is early/unaudited — never real funds.
USDC is the stated mainnet path; the asset stays configurable.
"""

from __future__ import annotations

import os
import socket
import threading
import time
from decimal import Decimal

from . import config
from .data import Asset


class PaymentError(RuntimeError):
    pass


class PaymentNotConfigured(PaymentError):
    pass


def _sanitize_no_proxy() -> None:
    for var in ("NO_PROXY", "no_proxy"):
        value = os.environ.get(var)
        if value:
            os.environ[var] = ",".join(
                e for e in value.split(",") if "[" not in e
            )


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def pay_for_licence(asset: Asset, receipt_id: str) -> str:
    """Pay the asset's price to its creator. Returns the Stellar tx hash.

    In mock mode (RIGHTS402_MOCK_PAYMENT=1) returns a clearly labelled
    `mock_tx_<receipt_id>` hash and never touches the chain.
    """
    if config.mock_payment_enabled():
        return f"mock_tx_{receipt_id}"

    agent_secret = config.get("AGENT_SECRET_KEY")
    creator_public = asset.creator_address or config.get("CREATOR_PUBLIC_KEY")
    facilitator_secret = config.get("FACILITATOR_SECRET_KEY")
    if not (agent_secret and creator_public and facilitator_secret):
        raise PaymentNotConfigured(
            "Testnet payment keys are not configured in backend/.env "
            "(or set RIGHTS402_MOCK_PAYMENT=1 for rehearsal)"
        )

    _sanitize_no_proxy()
    import httpx
    import uvicorn
    from fastapi import FastAPI
    from stellar_sdk import Asset as StellarAsset
    from stellar_sdk import Keypair, Network, SorobanServer
    from x402_stellar import (
        ExactStellarClient,
        ExactStellarFacilitator,
        PaidRoute,
        PaymentMiddleware,
        X402Client,
        read_payment_response,
    )

    rpc_url = config.get("SOROBAN_RPC_URL", "https://soroban-testnet.stellar.org")
    passphrase = Network.TESTNET_NETWORK_PASSPHRASE
    native_sac = StellarAsset.native().contract_id(passphrase)
    amount_stroops = int((asset.price_xlm * Decimal(10_000_000)).to_integral_value())
    if amount_stroops <= 0:
        raise PaymentError(f"Invalid licence price for {asset.id}")

    facilitator = ExactStellarFacilitator(
        Keypair.from_secret(facilitator_secret),
        SorobanServer(rpc_url),
        assets=[native_sac],
    )

    paid_app = FastAPI(title="Rights402 licence payment (internal)")
    paid_app.add_middleware(
        PaymentMiddleware,
        routes={
            "GET /internal/paid-licence": PaidRoute(
                pay_to=creator_public,
                amount=amount_stroops,
                asset=native_sac,
                description=f"Rights402 licence {receipt_id} for {asset.id}",
            )
        },
        facilitator=facilitator,
    )

    @paid_app.get("/internal/paid-licence")
    def paid_licence() -> dict:
        return {"asset_id": asset.id, "licence_id": receipt_id, "delivered": True}

    port = _free_port()
    server = uvicorn.Server(
        uvicorn.Config(paid_app, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(50):
            if server.started:
                break
            time.sleep(0.2)
        scheme = ExactStellarClient(
            Keypair.from_secret(agent_secret),
            SorobanServer(rpc_url),
            allowed_assets=[native_sac],
        )
        with X402Client(scheme, http=httpx.Client(timeout=120)) as http:
            response = http.get(f"http://127.0.0.1:{port}/internal/paid-licence")
        if response.status_code != 200:
            raise PaymentError(
                f"x402 payment route returned {response.status_code}: "
                f"{response.text[:200]}"
            )
        settlement = read_payment_response(response) or {}
        tx_hash = (
            settlement.get("transaction")
            or settlement.get("txHash")
            or settlement.get("hash")
        )
        if not tx_hash:
            raise PaymentError(f"No transaction hash in settlement: {settlement}")
        return tx_hash
    except PaymentError:
        raise
    except Exception as exc:  # noqa: BLE001 - surface as payment failure
        raise PaymentError(f"{type(exc).__name__}: {exc}") from exc
    finally:
        server.should_exit = True
        thread.join(timeout=10)
