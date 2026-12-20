# Rights402

Pay-per-use content licensing for AI agents, settled on Stellar.

A creator lists an asset with machine-readable licence terms. An AI agent
with a task and a budget searches the catalog, rejects assets that are over
budget or outside the licence rules, pays the creator on Stellar, verifies
the file hash, and produces a draft with attribution plus a licence receipt
containing the Stellar transaction hash.

## Layout

- `backend/` — Python + FastAPI service (catalog, agent policy, receipts,
  Stellar/x402 payment). See `backend/README.md` to run it.
- `frontend/` — Laravel Blade dashboard (teammate's side), calling the
  backend through one `Rights402Client` service class.

## Notes

- Hackathon demo settles in Stellar **testnet XLM** (Friendbot-funded, fully
  reproducible from a fresh clone). The payment asset is configurable; USDC
  is the mainnet path through the same x402 flow.
- Rights402 records licence terms and payment proof; it does not itself
  create or enforce copyright law.
