# Rights402 backend

Python + FastAPI backend for Rights402: pay-per-use content licensing for AI
agents, settled on Stellar. The Laravel Blade frontend talks to this service
only through the frozen API contract (`GET /health`, `GET /api/v1/assets`,
`POST /api/v1/agent/run`, `GET /api/v1/receipts/{id}`; see
`docs/api-contract.md`).

## Status

- Seed catalog of 10 assets in exact contract shapes (real catalog data is
  task T-12; creators currently share the demo payout account).
- Real agent policy checks: budget, commercial-use licence,
  sampling/derivative-use licence, relevance ranking, refusal with reasons
  when nothing fits. Creators can therefore use an agent to source a music
  loop they are actually allowed to sample, not just one they may play.
- **File-hash verification:** the delivered content's sha256 must match the
  asset's promised `file_hash`, or the agent excludes that asset and falls
  through to the next candidate — it never licenses a tampered file.
- **Real payment:** a licensed run pays the chosen asset's price to the
  creator on Stellar **testnet** through x402 (`x402-stellar`, self-run
  facilitator), and the receipt carries the real `stellar_tx_hash`.
- Receipts persist in SQLite (`rights402.db`, gitignored); Stellar holds
  the public payment proof, SQLite holds the licence record.
- No user accounts or passwords in the MVP. Secret keys live only in
  `backend/.env` (gitignored); `.env.example` lists names only.

## Run locally

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then run the spike once to create/fund testnet keys
python scripts/payment_spike.py
uvicorn app.main:app --port 8000
```

Then check:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/assets
curl -X POST http://127.0.0.1:8000/api/v1/agent/run \
  -H 'Content-Type: application/json' \
  -d '{"task":"Make a post about young Nigerians building in Web3","budget_xlm":"2.00","commercial_use":true}'
curl http://127.0.0.1:8000/api/v1/receipts/receipt_001
```

A licensed run takes a little while: x402 settlement on testnet is not
instant. Pre-fund accounts before the demo and show the decision log while
settlement completes.

## Environment variables

| Variable | Meaning |
|---|---|
| `STELLAR_NETWORK` | `stellar-testnet` for the hackathon demo |
| `PAYMENT_ASSET` | `XLM` on testnet; USDC is the mainnet path |
| `HORIZON_URL` / `SOROBAN_RPC_URL` / `FRIENDBOT_URL` | testnet endpoints |
| `AGENT_SECRET_KEY` | agent wallet that pays (secret, `.env` only) |
| `CREATOR_PUBLIC_KEY` | demo creator payout address |
| `FACILITATOR_SECRET_KEY` | self-run x402 facilitator (secret, `.env` only) |
| `RIGHTS402_MOCK_PAYMENT` | `1` = mock mode for tests/rehearsal (hashes labelled `mock_tx_...`); `0`/unset = real testnet payment when keys present |
| `RIGHTS402_DB_PATH` | SQLite receipt ledger path (default `rights402.db`) |

If payment keys are missing and mock mode is off, agent runs return
`503 {"error":"payment_not_configured", ...}`; a failed settlement returns
`502 {"error":"payment_failed", ...}` and no receipt is saved.

## Tests

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -q
```

Tests run in mock-payment mode against a throwaway SQLite DB (see
`tests/conftest.py`), covering contract shapes, policy refusals, hash
mismatch fall-through/refusal, receipt persistence, and payment failure.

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
