"""Agent policy: decide which asset (if any) may be licensed.

Day 1 this runs against the seed catalog with no payment. The payment step
(x402 on Stellar testnet) slots in after a `chosen` decision without
changing the response shape.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from .data import ASSETS, Asset, content_hash


def _relevance(asset: Asset, task: str) -> int:
    words = set(re.findall(r"[a-z0-9]+", task.lower()))
    return len(words.intersection(asset.tags))


HASH_MISMATCH_REASON = (
    "File hash mismatch: delivered file does not match the licence, "
    "refusing to license"
)


def verify_asset_hash(asset: Asset) -> bool:
    """True only if the delivered content matches the promised hash."""
    return bool(asset.content) and content_hash(asset.content) == asset.file_hash


def evaluate(
    task: str,
    budget_xlm: Decimal,
    commercial_use: bool,
    excluded: dict[str, str] | None = None,
    derivative_use: bool = False,
) -> dict:
    """Return decisions for every asset plus the chosen one (or None).

    `excluded` maps asset_id -> rejection reason for assets already ruled
    out this run (e.g. file-hash mismatch), so the agent can fall through
    to the next candidate instead of licensing a tampered file.
    """
    excluded = excluded or {}
    decisions: list[dict] = []
    candidates: list[Asset] = []
    # Relevance = how many task words match the asset's tags. The frontend
    # search summary groups by this score: an over-budget asset only counts
    # as "fits the description but over budget" when its score is above 0.
    scores = {asset.id: _relevance(asset, task) for asset in ASSETS}

    def decision(asset: Asset, action: str, reason: str) -> dict:
        return {
            "asset_id": asset.id,
            "action": action,
            "reason": reason,
            "relevance_score": scores[asset.id],
        }

    for asset in ASSETS:
        if asset.id in excluded:
            decisions.append(decision(asset, "rejected", excluded[asset.id]))
        elif commercial_use and not asset.commercial_use_allowed:
            decisions.append(
                decision(asset, "rejected", "Commercial use not allowed")
            )
        elif derivative_use and not asset.derivative_use_allowed:
            decisions.append(
                decision(asset, "rejected", "Sampling/derivative use not allowed")
            )
        elif asset.price_xlm > budget_xlm:
            decisions.append(decision(asset, "rejected", "Over budget"))
        elif scores[asset.id] == 0:
            # Never spend the budget on an asset that does not match the
            # task at all; if nothing matches, the run is refused.
            decisions.append(
                decision(
                    asset,
                    "rejected",
                    "Doesn't match the task description",
                )
            )
        else:
            candidates.append(asset)

    if not candidates:
        return {"chosen": None, "decisions": decisions}

    # Most relevant first; cheapest wins ties so the agent respects budget.
    chosen = sorted(candidates, key=lambda a: (-scores[a.id], a.price_xlm))[0]

    for asset in candidates:
        if asset.id == chosen.id:
            reason = "Within budget"
            if commercial_use:
                reason += ", commercial use allowed"
            if derivative_use:
                reason += ", sampling/derivative use allowed"
            if asset.attribution_required:
                reason += ", attribution included"
            decisions.append(decision(asset, "chosen", reason))
        else:
            decisions.append(
                decision(
                    asset,
                    "rejected",
                    "Valid licence, but another asset matched the task better",
                )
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
    derivative_use: bool = False,
) -> dict:
    issued = now or datetime.now(timezone.utc)
    expires = issued + timedelta(days=asset.licence_days)
    permitted_use = "commercial" if commercial_use else "personal"
    if derivative_use:
        permitted_use += " + derivative (sampling/remix)"
    return {
        "id": receipt_id,
        "asset_id": asset.id,
        "creator_name": asset.creator_name,
        "price_xlm": f"{asset.price_xlm:.2f}",
        "permitted_use": permitted_use,
        "issued_at": issued.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_hash": asset.file_hash,
        "stellar_tx_hash": stellar_tx_hash,
        "attribution_text": (
            f"{asset.category.capitalize()} by {asset.creator_name}, "
            "licensed via Rights402"
        ),
    }
