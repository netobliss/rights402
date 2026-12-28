"""Rights402 backend.

Serves the frozen API contract (docs/api-contract.md). A licensed agent
run verifies the delivered file hash, pays the creator on Stellar
testnet through x402, persists the receipt in SQLite, and returns the
real transaction hash. Mock-payment mode (RIGHTS402_MOCK_PAYMENT=1) is
for fast tests/demo rehearsal and labels its hashes `mock_tx_...`.
"""

from __future__ import annotations

import ipaddress
import logging
import threading
import time
from collections import defaultdict, deque
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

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

logger = logging.getLogger("rights402")

# --- Rate limiting for the public payment endpoint ---------------------------
# POST /api/v1/agent/run spends from the demo agent wallet, so an unthrottled
# script could drain its testnet balance before judging. In-memory per-IP
# sliding window is enough for the single-instance demo; a multi-instance or
# mainnet deployment needs a shared limiter plus per-agent authorisation.
RATE_LIMIT_WINDOW_SECONDS = 60


def _rate_limit_per_minute() -> int:
    try:
        return max(1, int(config.get("RIGHTS402_RATE_LIMIT_PER_MINUTE", "10")))
    except ValueError:
        return 10


class RateLimiter:
    """Thread-safe sliding-window limiter keyed by client IP."""

    def __init__(self, limit: int, window_seconds: int = RATE_LIMIT_WINDOW_SECONDS):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> tuple[bool, int]:
        """Record a hit; return (allowed, retry_after_seconds)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits[key]
            cutoff = now - self.window_seconds
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                retry_after = max(1, int(hits[0] + self.window_seconds - now) + 1)
                return False, retry_after
            hits.append(now)
            return True, 0


_agent_run_limiter = RateLimiter(_rate_limit_per_minute())


def _client_ip(request: Request) -> str:
    """Client IP behind Railway's proxy.

    Railway terminates TLS and forwards the original client in
    X-Forwarded-For; take its first entry when it parses as an IP, else fall
    back to the direct peer. A spoofed header only moves the caller into a
    different bucket on this demo endpoint; it grants no access.
    """
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        candidate = forwarded.split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


# CSP must allow the single-file demo's inline script/style and same-origin
# API/preview calls; localhost API origins stay allowed for local development
# with the ?api= override. Everything else is locked to self/none.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "media-src 'self'; "
    "connect-src 'self' http://127.0.0.1:8000 http://localhost:8000; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/v1/agent/run":
        allowed, retry_after = _agent_run_limiter.allow(_client_ip(request))
        if not allowed:
            response = JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limited",
                    "message": "Too many agent runs; please wait and retry",
                },
            )
            response.headers["Retry-After"] = str(retry_after)
            _add_security_headers(request, response)
            return response
    response = await call_next(request)
    _add_security_headers(request, response)
    return response


def _add_security_headers(request: Request, response) -> None:
    response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()"
    )
    # HSTS only over HTTPS (Railway sets x-forwarded-proto); sending it over
    # plain local HTTP would be ignored at best and confusing at worst.
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    if proto == "https":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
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
    # Bounds keep the public endpoint cheap to evaluate: demo tasks are one
    # sentence and catalog prices top out at 5 XLM, so these are generous.
    task: str = Field(min_length=1, max_length=500)
    budget_xlm: Decimal = Field(gt=0, le=Decimal("100"))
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
    except PaymentNotConfigured:
        # Detail stays in server logs; clients get a generic message so
        # internal configuration/exception text never leaks through the API.
        logger.exception("Payment not configured for receipt %s", receipt_id)
        return _error(
            503, "payment_not_configured", "Payment is not configured on the server"
        )
    except PaymentError:
        logger.exception("Stellar testnet payment failed for receipt %s", receipt_id)
        return _error(
            502,
            "payment_failed",
            "Stellar testnet payment failed; no licence was issued",
        )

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
