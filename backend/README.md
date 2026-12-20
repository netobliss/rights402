# Rights402 backend

Python + FastAPI backend for Rights402: pay-per-use content licensing for AI
agents, settled on Stellar. The Laravel Blade frontend talks to this service
only through the frozen API contract (`GET /health`, `GET /api/v1/assets`,
`POST /api/v1/agent/run`, `GET /api/v1/receipts/{id}`).

## Status (Day 1)

- Mock catalog of 8 seed assets in exact contract shapes.
- Real agent policy checks: budget, commercial-use licence, relevance ranking,
  refusal with reasons when nothing fits.
- Receipts stored in memory; `stellar_tx_hash` is a mock placeholder until
  the payment step is wired in (see `scripts/payment_spike.py`).
- No user accounts or passwords in the MVP. Secret keys live only in
  `backend/.env` (gitignored); `.env.example` lists names only.

## Run locally

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in testnet keys after running the spike
uvicorn app.main:app --reload --port 8000
```

Then check:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/assets
curl -X POST http://127.0.0.1:8000/api/v1/agent/run \
  -H 'Content-Type: application/json' \
  -d '{"task":"Make a post about young Nigerians building in Web3","budget_xlm":"2.00","commercial_use":true}'
```

## Tests

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -q
```

## Payment spike

```bash
cd backend
source .venv/bin/activate
python scripts/payment_spike.py
```

Creates/funds Stellar **testnet** accounts via Friendbot and attempts one
0.1 XLM payment through x402 (`x402-stellar`), falling back to a direct
testnet payment with a licence ID in the memo if x402 blocks. Testnet XLM is
used for the spike and demo; the asset is configurable (`PAYMENT_ASSET`) and
USDC is the mainnet path. Never use these keys or this early x402 package
with real funds.
