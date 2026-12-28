"""Contract tests: response shapes must match Rights402-api-contract.md."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

ASSET_FIELDS = {
    "id",
    "title",
    "creator_name",
    "category",
    "price_xlm",
    "commercial_use_allowed",
    "derivative_use_allowed",
    "attribution_required",
    "licence_days",
    "preview_url",
    "file_hash",
}

RECEIPT_FIELDS = {
    "id",
    "asset_id",
    "creator_name",
    "price_xlm",
    "permitted_use",
    "issued_at",
    "expires_at",
    "file_hash",
    "stellar_tx_hash",
    "attribution_text",
}


def test_health_shape():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "network": "stellar-testnet",
        "asset": "XLM",
    }


def test_assets_shape_and_seed_cases():
    response = client.get("/api/v1/assets")
    assert response.status_code == 200
    assets = response.json()["assets"]
    assert 6 <= len(assets) <= 12
    for asset in assets:
        assert set(asset.keys()) == ASSET_FIELDS
    # Demo seed cases must exist: one personal-use-only, one pricey asset.
    assert any(not a["commercial_use_allowed"] for a in assets)
    assert any(float(a["price_xlm"]) >= 5.0 for a in assets)
    # Creator-sampling seed cases: one music loop that cannot be sampled,
    # and one that explicitly allows derivative use.
    music = [a for a in assets if a["category"] == "music"]
    assert any(not a["derivative_use_allowed"] for a in music)
    assert any(a["derivative_use_allowed"] for a in music)


def test_agent_run_licensed_rejects_personal_and_over_budget():
    response = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Make a post about young Nigerians building in Web3",
            "budget_xlm": "2.00",
            "commercial_use": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "licensed"
    assert set(body["receipt"].keys()) == RECEIPT_FIELDS
    assert body["receipt"]["permitted_use"] == "commercial"
    assert float(body["amount_spent_xlm"]) <= 2.0
    assert (
        abs(
            float(body["amount_spent_xlm"])
            + float(body["budget_remaining_xlm"])
            - 2.0
        )
        < 1e-9
    )

    decisions = {d["asset_id"]: d for d in body["decisions"]}
    # asset_002 is personal-use only; asset_003 costs 5.00 XLM.
    assert decisions["asset_002"]["action"] == "rejected"
    assert decisions["asset_002"]["reason"] == "Commercial use not allowed"
    assert decisions["asset_003"]["action"] == "rejected"
    assert decisions["asset_003"]["reason"] == "Over budget"
    assert decisions[body["chosen_asset_id"]]["action"] == "chosen"
    assert body["receipt"]["attribution_text"] in body["draft_text"]


def test_agent_run_refused_when_budget_too_small():
    response = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Make a post about young Nigerians building in Web3",
            "budget_xlm": "0.05",
            "commercial_use": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "refused"
    assert body["reason"] == "No asset fits the budget and licence rules"
    assert all(d["action"] == "rejected" for d in body["decisions"])


def test_receipt_round_trip_and_404_shape():
    run = client.post(
        "/api/v1/agent/run",
        json={"task": "Lagos skyline post", "budget_xlm": "2.00", "commercial_use": True},
    ).json()
    receipt_id = run["receipt"]["id"]

    fetched = client.get(f"/api/v1/receipts/{receipt_id}")
    assert fetched.status_code == 200
    assert fetched.json() == run["receipt"]

    missing = client.get("/api/v1/receipts/receipt_999")
    assert missing.status_code == 404
    assert missing.json() == {
        "error": "receipt_not_found",
        "message": "No receipt with that ID",
    }


def test_invalid_request_uses_shared_error_shape():
    response = client.post("/api/v1/agent/run", json={"task": "x"})
    assert response.status_code == 422
    body = response.json()
    assert set(body.keys()) == {"error", "message"}


def test_mock_mode_run_labels_tx_hash():
    body = client.post(
        "/api/v1/agent/run",
        json={"task": "Lagos skyline post", "budget_xlm": "2.00", "commercial_use": True},
    ).json()
    assert body["status"] == "licensed"
    # Mock hashes are clearly labelled, never mistaken for real tx hashes.
    assert body["receipt"]["stellar_tx_hash"] == f"mock_tx_{body['receipt']['id']}"


def test_receipt_persists_in_sqlite():
    from app.db import ReceiptStore, get_store

    body = client.post(
        "/api/v1/agent/run",
        json={"task": "Afrobeats stage post", "budget_xlm": "2.00", "commercial_use": True},
    ).json()
    receipt_id = body["receipt"]["id"]
    # A brand-new store instance on the same DB file sees the receipt:
    # it is persisted in SQLite, not held in process memory.
    fresh = ReceiptStore(get_store().path)
    assert fresh.get(receipt_id) == body["receipt"]


def test_hash_mismatch_falls_through_to_next_asset(monkeypatch):
    from dataclasses import replace

    from app import policy

    tampered = [
        replace(a, content=b"tampered bytes") if a.id == "asset_004" else a
        for a in policy.ASSETS
    ]
    monkeypatch.setattr(policy, "ASSETS", tampered)
    body = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Make a post about young Nigerians building in Web3",
            "budget_xlm": "2.00",
            "commercial_use": True,
        },
    ).json()
    assert body["status"] == "licensed"
    assert body["chosen_asset_id"] != "asset_004"
    decisions = {d["asset_id"]: d for d in body["decisions"]}
    assert decisions["asset_004"]["action"] == "rejected"
    assert "hash mismatch" in decisions["asset_004"]["reason"].lower()


def test_hash_mismatch_refuses_when_no_valid_asset(monkeypatch):
    from dataclasses import replace

    from app import policy

    only_tampered = [replace(policy.ASSETS[0], content=b"tampered bytes")]
    monkeypatch.setattr(policy, "ASSETS", only_tampered)
    body = client.post(
        "/api/v1/agent/run",
        json={"task": "Lagos skyline post", "budget_xlm": "2.00", "commercial_use": True},
    ).json()
    assert body["status"] == "refused"
    assert "hash" in body["reason"].lower()
    assert "receipt" not in body


def test_verify_asset_hash_unit():
    from dataclasses import replace

    from app.data import ASSETS
    from app.policy import verify_asset_hash

    assert verify_asset_hash(ASSETS[0])
    assert not verify_asset_hash(replace(ASSETS[0], content=b"other"))
    assert not verify_asset_hash(replace(ASSETS[0], content=b""))


def test_payment_failure_returns_error_and_saves_no_receipt(monkeypatch):
    from app import main
    from app.db import get_store
    from app.payments import PaymentError

    def boom(asset, receipt_id):
        raise PaymentError("settlement timed out")

    monkeypatch.setattr(main, "pay_for_licence", boom)
    before = get_store().next_receipt_id()
    response = client.post(
        "/api/v1/agent/run",
        json={"task": "Lagos skyline post", "budget_xlm": "2.00", "commercial_use": True},
    )
    assert response.status_code == 502
    assert response.json()["error"] == "payment_failed"
    # Raw exception detail is logged server-side, never returned to clients.
    assert "settlement timed out" not in response.text
    assert get_store().get(before) is None


def test_agent_run_creator_sampling_requires_derivative_licence():
    response = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Find an Afrobeat loop I can sample in a monetised song",
            "budget_xlm": "2.00",
            "commercial_use": True,
            "derivative_use": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "licensed"
    # asset_009 is cheaper and commercial, but sampling is not licensed.
    # asset_011 (Lulu's hero loop) allows derivative use and matches the
    # loop/sample/song task best, so the agent pays for it.
    assert body["chosen_asset_id"] == "asset_011"
    decisions = {d["asset_id"]: d for d in body["decisions"]}
    assert decisions["asset_009"]["action"] == "rejected"
    assert decisions["asset_009"]["reason"] == "Sampling/derivative use not allowed"
    assert "sampling/derivative use allowed" in decisions["asset_011"]["reason"]
    assert body["receipt"]["permitted_use"] == "commercial + derivative (sampling/remix)"


def test_hero_asset_previews_are_served():
    # preview_url is backend-relative; Blade prefixes the backend base URL,
    # so the backend itself must return the hero files, not a 404.
    assets = {a["id"]: a for a in client.get("/api/v1/assets").json()["assets"]}
    for hero_id in ("asset_011", "asset_012"):
        response = client.get(assets[hero_id]["preview_url"])
        assert response.status_code == 200
        assert len(response.content) > 0


def test_cors_origins_include_configured_frontend(monkeypatch):
    from app import main

    monkeypatch.setenv(
        "RIGHTS402_CORS_ORIGINS",
        "https://rights402-frontend.up.railway.app, https://example.com",
    )
    assert main.cors_origins() == [
        "http://127.0.0.1:8001",
        "http://localhost:8001",
        "https://rights402-frontend.up.railway.app",
        "https://example.com",
    ]


def test_decisions_carry_relevance_score_for_search_summary():
    response = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Make a post about young Nigerians building in Web3",
            "budget_xlm": "2.00",
            "commercial_use": True,
        },
    )
    body = response.json()
    assert body["status"] == "licensed"
    decisions = {d["asset_id"]: d for d in body["decisions"]}
    assert all(isinstance(d["relevance_score"], int) for d in decisions.values())
    # Chosen asset matched the task; the over-budget Lekki aerial did not,
    # so the summary must not list it as "fits description but over budget".
    assert decisions[body["chosen_asset_id"]]["relevance_score"] > 0
    assert decisions["asset_003"]["reason"] == "Over budget"
    assert decisions["asset_003"]["relevance_score"] == 0


def test_agent_run_refused_when_nothing_matches_task():
    response = client.post(
        "/api/v1/agent/run",
        json={
            "task": "Underwater basket weaving championship highlights",
            "budget_xlm": "2.00",
            "commercial_use": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "refused"
    assert body["reason"] == "No asset matches the task description"
    assert "receipt" not in body
    assert all(d["action"] == "rejected" for d in body["decisions"])
    assert all(d["relevance_score"] == 0 for d in body["decisions"])


def test_backup_demo_frontend_is_served_same_origin():
    for path in ("/", "/demo"):
        response = client.get(path)
        assert response.status_code == 200
        assert "Rights402" in response.text
        assert 'get("api") || ""' in response.text


def test_security_headers_present_on_api_and_demo():
    for path in ("/health", "/"):
        response = client.get(path)
        assert response.status_code == 200
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "no-referrer"
        # Plain HTTP locally: no HSTS. Behind Railway's TLS it must appear.
        assert "strict-transport-security" not in response.headers
    https = client.get("/health", headers={"x-forwarded-proto": "https"})
    assert "max-age=31536000" in https.headers["strict-transport-security"]


def test_agent_run_input_bounds():
    too_long = client.post(
        "/api/v1/agent/run",
        json={"task": "x" * 501, "budget_xlm": "2.00", "commercial_use": True},
    )
    assert too_long.status_code == 422
    assert set(too_long.json().keys()) == {"error", "message"}

    too_rich = client.post(
        "/api/v1/agent/run",
        json={"task": "Lagos skyline post", "budget_xlm": "100.01", "commercial_use": True},
    )
    assert too_rich.status_code == 422
    assert set(too_rich.json().keys()) == {"error", "message"}


def test_rate_limiter_sliding_window_unit():
    from app.main import RateLimiter

    limiter = RateLimiter(limit=2, window_seconds=60)
    assert limiter.allow("1.2.3.4", now=100.0)[0]
    assert limiter.allow("1.2.3.4", now=101.0)[0]
    allowed, retry_after = limiter.allow("1.2.3.4", now=102.0)
    assert not allowed
    assert 0 < retry_after <= 60
    # A different IP has its own bucket; the window slides open again.
    assert limiter.allow("5.6.7.8", now=102.0)[0]
    assert limiter.allow("1.2.3.4", now=161.0)[0]


def test_agent_run_rate_limited_returns_structured_429(monkeypatch):
    from app import main

    monkeypatch.setattr(main, "_agent_run_limiter", main.RateLimiter(limit=2))
    payload = {
        "task": "Find an afrobeat loop to sample for a song",
        "budget_xlm": "0.05",
        "commercial_use": True,
        "derivative_use": True,
    }
    assert client.post("/api/v1/agent/run", json=payload).status_code == 200
    assert client.post("/api/v1/agent/run", json=payload).status_code == 200
    blocked = client.post("/api/v1/agent/run", json=payload)
    assert blocked.status_code == 429
    assert blocked.json() == {
        "error": "rate_limited",
        "message": "Too many agent runs; please wait and retry",
    }
    assert int(blocked.headers["retry-after"]) >= 1
    # Security headers ride along even on the 429.
    assert blocked.headers["x-content-type-options"] == "nosniff"
    # Read-only endpoints are not rate limited.
    assert client.get("/health").status_code == 200
