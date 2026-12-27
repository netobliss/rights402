"""Rights402 backend.

Serves the frozen API contract (docs/api-contract.md). A licensed agent
run verifies the delivered file hash, pays the creator on Stellar
testnet through x402, persists the receipt in SQLite, and returns the
real transaction hash. Mock-payment mode (RIGHTS402_MOCK_PAYMENT=1) is
for fast tests/demo rehearsal and labels its hashes `mock_tx_...`.
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config
from .data import ASSETS
from .db import get_store
from .payments import PaymentError, PaymentNotConfigured, pay_for_licence
from .policy import HASH_MISMATCH_REASON, build_receipt, evaluate, verify_asset_hash

app = FastAPI(title="Rights402 backend", version="0.2.0")


def cors_origins() -> list[str]:
    """Browser origins allowed to call the API.

    Local frontend origins are always allowed for development. Deployed
    frontends are added through RIGHTS402_CORS_ORIGINS as a comma-separated
    list, so hosting does not require a code change.
    """
    extra = [
        origin.strip()
        for origin in config.get("RIGHTS402_CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    return ["http://127.0.0.1:8001", "http://localhost:8001", *extra]


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Catalog preview_url values are backend-relative ("/previews/..."), so the
# backend must actually serve those files or Blade renders broken previews.
# Real catalog files live in backend/assets/; seed assets without a real
# file yet will 404 here and the frontend should show a placeholder.
_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
if _ASSETS_DIR.is_dir():
    app.mount("/previews", StaticFiles(directory=_ASSETS_DIR), name="previews")

# Backup demo frontend, served same-origin so the public Railway link opens
# straight into the tested catalog/agent UI without CORS or a second service.
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@app.get("/", include_in_schema=False)
@app.get("/demo", include_in_schema=False)
def demo_frontend() -> FileResponse:
    return FileResponse(_STATIC_DIR / "index.html", media_type="text/html")


class AgentRunRequest(BaseModel):
    task: str = Field(min_length=1)
    budget_xlm: Decimal = Field(gt=0)
    commercial_use: bool
    # Optional and defaults to False so existing frontend requests that do
    # not send this field keep working unchanged.
    derivative_use: bool = False


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"error": code, "message": message}
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return _error(422, "invalid_request", "Request body does not match the API contract")


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code == 404:
        return _error(404, "not_found", "No such route")
    return _error(exc.status_code, "http_error", str(exc.detail))


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "network": config.get("STELLAR_NETWORK", "stellar-testnet"),
        "asset": config.get("PAYMENT_ASSET", "XLM"),
    }


@app.get("/api/v1/assets")
def list_assets() -> dict:
    return {"assets": [asset.to_contract() for asset in ASSETS]}


@app.post("/api/v1/agent/run")
def agent_run(payload: AgentRunRequest):
    # Policy + hash verification: if the best asset's delivered file does
    # not match its promised hash, exclude it and fall through to the
    # next candidate. The agent never licenses a tampered file.
    excluded: dict[str, str] = {}
    while True:
        result = evaluate(
            payload.task,
            payload.budget_xlm,
            payload.commercial_use,
            excluded,
            derivative_use=payload.derivative_use,
        )
        chosen = result["chosen"]
        if chosen is None or verify_asset_hash(chosen):
            break
        excluded[chosen.id] = HASH_MISMATCH_REASON

    if chosen is None:
        if excluded:
            reason = (
                "Delivered file hash did not match the licence; "
                "refusing to license"
            )
        elif all(d["relevance_score"] == 0 for d in result["decisions"]):
            reason = "No asset matches the task description"
        else:
            reason = "No asset fits the budget and licence rules"
        return {"status": "refused", "reason": reason, "decisions": result["decisions"]}

    store = get_store()
    receipt_id = store.next_receipt_id()
    try:
        tx_hash = pay_for_licence(chosen, receipt_id)
    except PaymentNotConfigured as exc:
        return _error(503, "payment_not_configured", str(exc))
    except PaymentError as exc:
        return _error(502, "payment_failed", f"Stellar testnet payment failed: {exc}")

    receipt = build_receipt(
        receipt_id=receipt_id,
        asset=chosen,
        commercial_use=payload.commercial_use,
        stellar_tx_hash=tx_hash,
        derivative_use=payload.derivative_use,
    )
    store.save(receipt)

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
    receipt = get_store().get(receipt_id)
    if receipt is None:
        return _error(404, "receipt_not_found", "No receipt with that ID")
    return receipt
