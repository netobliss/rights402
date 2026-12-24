# Rights402 API contract (frozen v1, 21 Dec 2026)

Status: **final for the Stellar Hacks MVP.** Both sides build against this version. A change after freezing needs agreement in chat first, then the same change on both sides the same day — no silent field renames.

Purpose: freeze the boundary between the Laravel Blade frontend and the Python/FastAPI backend, so a mistake in one side never forces a rewrite of the other.

## Conventions

- Local base URLs: backend `http://127.0.0.1:8000`, Laravel frontend `http://127.0.0.1:8001`. In deployment the frontend reads the backend base URL from its own environment config; no endpoint path changes.
- Money is always a string in XLM with two decimals (`"2.00"`), never a JSON number, so neither side loses precision.
- Timestamps are ISO 8601 UTC strings.
- No authentication in the MVP: no sign-ins, tokens or user accounts on any endpoint.
- The frontend only talks to the backend through these endpoints, wrapped in one Laravel service class (for example `Rights402Client`), so if a field ever changes, only that class changes — not every Blade page.
- The backend returns exactly these JSON shapes. Real Stellar testnet payment already runs behind them; the frontend does not change when catalog data changes.
- `preview_url` is backend-relative (`/previews/...`): Blade must prefix the backend base URL before rendering it, or the browser resolves it against the Laravel domain. The two hero assets (asset_011, asset_012) serve real files; seed assets without a real file yet return 404, so the catalog should show a placeholder on preview error.

## GET /health

Response 200:
```json
{ "status": "ok", "network": "stellar-testnet", "asset": "XLM" }
```

## GET /api/v1/assets

Response 200:
```json
{
  "assets": [
    {
      "id": "asset_001",
      "title": "Lagos skyline at dusk",
      "creator_name": "Ada Creator",
      "category": "photo",
      "price_xlm": "0.50",
      "commercial_use_allowed": true,
      "derivative_use_allowed": false,
      "attribution_required": true,
      "licence_days": 30,
      "preview_url": "/previews/asset_001.jpg",
      "file_hash": "sha256:..."
    }
  ]
}
```

## POST /api/v1/agent/run

Request:
```json
{
  "task": "Make a post about young Nigerians building in Web3",
  "budget_xlm": "2.00",
  "commercial_use": true,
  "derivative_use": false
}
```

`derivative_use` is optional and defaults to `false`, so existing requests keep working. Set it to `true` when a creator's agent needs sampling/remix permission; the backend then rejects assets whose `derivative_use_allowed` is `false`, even if commercial use is allowed.

Response 200 (licence bought):
```json
{
  "status": "licensed",
  "chosen_asset_id": "asset_001",
  "amount_spent_xlm": "0.50",
  "budget_remaining_xlm": "1.50",
  "decisions": [
    { "asset_id": "asset_002", "action": "rejected", "reason": "Commercial use not allowed", "relevance_score": 2 },
    { "asset_id": "asset_003", "action": "rejected", "reason": "Over budget", "relevance_score": 0 },
    { "asset_id": "asset_001", "action": "chosen", "reason": "Within budget, commercial use allowed, attribution included", "relevance_score": 1 }
  ],
  "receipt": {
    "id": "receipt_001",
    "asset_id": "asset_001",
    "creator_name": "Ada Creator",
    "price_xlm": "0.50",
    "permitted_use": "commercial",
    "issued_at": "2026-12-23T12:00:00Z",
    "expires_at": "2027-01-22T12:00:00Z",
    "file_hash": "sha256:...",
    "stellar_tx_hash": "...",
    "attribution_text": "Photo by Ada Creator, licensed via Rights402"
  },
  "draft_text": "Young Nigerians are building in Web3... Photo by Ada Creator, licensed via Rights402"
}
```

Response 200 (nothing bought — still a success response, the agent refused):
```json
{
  "status": "refused",
  "reason": "No asset fits the budget and licence rules",
  "decisions": [
    { "asset_id": "asset_001", "action": "rejected", "reason": "Over budget", "relevance_score": 1 }
  ]
}
```

## GET /api/v1/receipts/{receipt_id}

Response 200: the same `receipt` object as above.
Response 404:
```json
{ "error": "receipt_not_found", "message": "No receipt with that ID" }
```

## Error shape (all endpoints)

```json
{ "error": "short_code", "message": "Human-readable explanation" }
```

Error codes the frontend must handle:

| HTTP | `error` | Meaning |
|---|---|---|
| 404 | `receipt_not_found` | No receipt with that ID |
| 404 | `not_found` | No such route |
| 422 | `invalid_request` | Request body does not match this contract |
| 502 | `payment_failed` | Stellar testnet payment failed; no receipt was saved |
| 503 | `payment_not_configured` | Backend payment keys are not configured |

A refused agent run is **not** an error: it returns HTTP 200 with `"status": "refused"` and the decision list, so the frontend renders the reasons instead of an error page.

## Frontend checklist (frozen v1)

- Catalog page: `GET /api/v1/assets`; show title, creator, category, `price_xlm`, and badges from `commercial_use_allowed` and `derivative_use_allowed` ("Sampling allowed").
- Agent form: task, budget, commercial-use toggle, and a "Sampling/remix" checkbox sending `derivative_use`.
- Result view: a search summary grouping `decisions` — chosen; fits description and budget but not chosen; fits description (`relevance_score` above 0) but over budget; rejected for licence/hash reasons; and a collapsed count for `relevance_score` 0 (doesn't match the description, whatever its price). Join each `asset_id` to the catalog data already fetched from `GET /api/v1/assets` for title, creator, price and preview. Show amount spent, budget remaining, draft text, and the receipt including `stellar_tx_hash` linked to the Stellar testnet explorer. If nothing matches the task, the run returns `status: "refused"` with reason "No asset matches the task description" and buys nothing.
- Loading, empty and error states for every call, using the shared error shape above.

## Integration checkpoints

- Backend already serves these shapes with real testnet payment and a SQLite receipt ledger; 13 backend tests cover the contract.
- First joint run: frontend and backend together locally (8001 → 8000); fix mismatches while they are small.
- Both sides merge small pieces to `main` daily once branches share history.
