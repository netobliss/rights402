"""Rights402 backend — Day 1 skeleton.

Serves the frozen API contract (see Rights402-api-contract.md) with seed
data and real policy checks, but no payment yet. The Stellar/x402 payment
step replaces MOCK_TX_HASH behind the same response shapes.
"""

from __future__ import annotations

import os
from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from .data import ASSETS
from .policy import build_receipt, evaluate

MOCK_TX_HASH = "mock_tx_hash_replace_with_testnet_payment"

app = FastAPI(title="Rights402 backend", version="0.1.0")

# Laravel Blade frontend runs locally on port 8001 during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8001", "http://localhost:8001"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# In-memory receipt store for the mock. Replaced by SQLite in the real API.
_receipts: dict[str, dict] = {}
_receipt_counter = 0


class AgentRunRequest(BaseModel):
    task: str = Field(min_length=1)
    budget_xlm: Decimal = Field(gt=0)
    commercial_use: bool


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"error": code, "message": message}
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return _error(422, "invalid_request", "Request body does not match the API contract")


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    if exc.status_code == 404:
        return _error(404, "not_found", "No such route")
    return _error(exc.status_code, "http_error", str(exc.detail))


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "network": os.environ.get("STELLAR_NETWORK", "stellar-testnet"),
        "asset": os.environ.get("PAYMENT_ASSET", "XLM"),
    }


@app.get("/api/v1/assets")
def list_assets() -> dict:
    return {"assets": [asset.to_contract() for asset in ASSETS]}


@app.post("/api/v1/agent/run")
def agent_run(payload: AgentRunRequest) -> dict:
    global _receipt_counter
    result = evaluate(payload.task, payload.budget_xlm, payload.commercial_use)
    chosen = result["chosen"]

    if chosen is None:
        return {
            "status": "refused",
            "reason": "No asset fits the budget and licence rules",
            "decisions": result["decisions"],
        }

    _receipt_counter += 1
    receipt = build_receipt(
        receipt_id=f"receipt_{_receipt_counter:03d}",
        asset=chosen,
        commercial_use=payload.commercial_use,
        stellar_tx_hash=MOCK_TX_HASH,
    )
    _receipts[receipt["id"]] = receipt

    remaining = payload.budget_xlm - chosen.price_xlm
    return {
        "status": "licensed",
        "chosen_asset_id": chosen.id,
        "amount_spent_xlm": f"{chosen.price_xlm:.2f}",
        "budget_remaining_xlm": f"{remaining:.2f}",
        "decisions": result["decisions"],
        "receipt": receipt,
        "draft_text": f"{payload.task}. {receipt['attribution_text']}",
    }


@app.get("/api/v1/receipts/{receipt_id}")
def get_receipt(receipt_id: str):
    receipt = _receipts.get(receipt_id)
    if receipt is None:
        return _error(404, "receipt_not_found", "No receipt with that ID")
    return receipt
