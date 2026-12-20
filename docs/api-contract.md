# Rights402 API contract (draft v1, 19 Dec 2026)

Purpose: freeze the boundary between the Laravel Blade frontend and the Python/FastAPI backend before either side builds pages or logic, so a mistake in one side never forces a rewrite of the other.

Rules:
- The frontend only talks to the backend through these endpoints.
- The frontend wraps all calls in one Laravel service class (for example `Rights402Client`), so if a field changes, only that class changes — not every Blade page.
- The backend returns exactly these JSON shapes, with mock data first, real logic second.
- Any change to this contract is agreed in chat first, then made on both sides the same day.
- Both sides merge to `main` at least once a day; no long-lived personal branches.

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
    { "asset_id": "asset_002", "action": "rejected", "reason": "Commercial use not allowed" },
    { "asset_id": "asset_003", "action": "rejected", "reason": "Over budget" },
    { "asset_id": "asset_001", "action": "chosen", "reason": "Within budget, commercial use allowed, attribution included" }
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
    { "asset_id": "asset_001", "action": "rejected", "reason": "Over budget" }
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

## Integration checkpoints

- Day 1: backend serves mock responses in exactly these shapes; frontend builds pages against the mock.
- Day 2: frontend and backend run together locally for the first time; fix mismatches while they are small.
- After that: real payment logic replaces the mock behind the same shapes. The frontend should not need to change.
