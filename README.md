# Rights402

Pay-per-use content licensing for AI agents, settled on Stellar.

A creator lists an asset with machine-readable licence terms. An AI agent
with a task and a budget searches the catalog, rejects assets that are over
budget or outside the licence rules, verifies the file hash, pays the creator
on Stellar through x402, and produces a licence receipt containing the
Stellar transaction hash. Refusals are first-class: an over-budget or
non-sampleable asset is rejected with a stated reason, never silently used.

**Live demo:** https://rights402-production.up.railway.app
(the demo UI is at `/` and `/demo`; health check at `/health`)

## Try the two hero runs

1. **Sampling** — ask for a music loop you may sample commercially. The agent
   refuses cheaper loops that don't allow sampling and a premium loop over
   budget, then licenses Lulu's "Monica Money Groove" loop for 0.80 XLM.
   Hosted proof (28 Dec 2026, receipt_001):
   tx `9af094fbc3b912d8a2454cabbd1df0f58e1622891c4e1e9b5c6450db82ed1398`
2. **Commercial use** — ask for a photo for a brand campaign. The agent
   licenses "Lagos shopfront at golden hour" for 0.70 XLM (commercial
   allowed, sampling not allowed).
   Hosted proof (28 Dec 2026, receipt_002):
   tx `97c16b9529e5c4bab730b2dcf3c6a24baecbfedd11747fad6df0205619164d2e`
3. **Refusal** — run either task with a 0.05 XLM budget: nothing is licensed,
   and the result states why each candidate was refused.

## Layout

- `backend/` — Python + FastAPI service (catalog of 12 assets, agent policy
  engine, file-hash verification, Stellar/x402 payment, SQLite licence-receipt
  ledger) plus the same-origin web demo served at `/` and `/demo`.
  See `backend/README.md` for environment variables and the full API.
- `frontend/` — Laravel Blade dashboard (teammate's side, on the `boundless`
  branch), calling the backend through one `Rights402Client` service class.
  The submitted demo uses the same-origin frontend above.

## Run locally

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # names only; fill in testnet keys, never commit them
python scripts/payment_spike.py   # creates/funds Stellar testnet keys
uvicorn app.main:app --port 8000
```

Then open http://127.0.0.1:8000/demo, or check the API:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/assets
```

Tests (22 passing):

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest tests/ -q
```

## Notes

- Hackathon demo settles in Stellar **testnet XLM** (Friendbot-funded, fully
  reproducible from a fresh clone). The payment asset is configurable; USDC
  is the mainnet path through the same x402 flow.
- The MVP intentionally has no user accounts — a demo agent wallet and creator
  Stellar addresses stand in for sign-in. Secret keys live only in backend
  environment variables.
- Rights402 records licence terms and payment proof; it does not itself
  create or enforce copyright law.
