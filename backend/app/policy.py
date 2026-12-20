"""Agent policy: decide which asset (if any) may be licensed.

Day 1 this runs against the seed catalog with no payment. The payment step
(x402 on Stellar testnet) slots in after a `chosen` decision without
changing the response shape.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from .data import ASSETS, Asset


def _relevance(asset: Asset, task: str) -> int:
    words = set(re.findall(r"[a-z0-9]+", task.lower()))
    return len(words.intersection(asset.tags))


def evaluate(task: str, budget_xlm: Decimal, commercial_use: bool) -> dict:
    """Return decisions for every asset plus the chosen one (or None)."""
    decisions: list[dict] = []
    candidates: list[Asset] = []

    for asset in ASSETS:
        if commercial_use and not asset.commercial_use_allowed:
            decisions.append(
                {
                    "asset_id": asset.id,
                    "action": "rejected",
                    "reason": "Commercial use not allowed",
                }
            )
        elif asset.price_xlm > budget_xlm:
            decisions.append(
                {
                    "asset_id": asset.id,
                    "action": "rejected",
                    "reason": "Over budget",
                }
            )
        else:
            candidates.append(asset)

    if not candidates:
        return {"chosen": None, "decisions": decisions}

    # Most relevant first; cheapest wins ties so the agent respects budget.
    chosen = sorted(
        candidates, key=lambda a: (-_relevance(a, task), a.price_xlm)
    )[0]

    for asset in candidates:
        if asset.id == chosen.id:
            reason = "Within budget"
            if commercial_use:
                reason += ", commercial use allowed"
            if asset.attribution_required:
                reason += ", attribution included"
            decisions.append(
                {"asset_id": asset.id, "action": "chosen", "reason": reason}
            )
        else:
            decisions.append(
                {
                    "asset_id": asset.id,
                    "action": "rejected",
                    "reason": "Valid licence, but another asset matched the task better",
                }
            )

    # Keep decisions in catalog order for a stable, readable demo display.
    order = {asset.id: index for index, asset in enumerate(ASSETS)}
    decisions.sort(key=lambda d: order[d["asset_id"]])
    return {"chosen": chosen, "decisions": decisions}


def build_receipt(
    receipt_id: str,
    asset: Asset,
    commercial_use: bool,
    stellar_tx_hash: str,
    now: datetime | None = None,
) -> dict:
    issued = now or datetime.now(timezone.utc)
    expires = issued + timedelta(days=asset.licence_days)
    return {
        "id": receipt_id,
        "asset_id": asset.id,
        "creator_name": asset.creator_name,
        "price_xlm": f"{asset.price_xlm:.2f}",
        "permitted_use": "commercial" if commercial_use else "personal",
        "issued_at": issued.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_hash": asset.file_hash,
        "stellar_tx_hash": stellar_tx_hash,
        "attribution_text": (
            f"{asset.category.capitalize()} by {asset.creator_name}, "
            "licensed via Rights402"
        ),
    }
