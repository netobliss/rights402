"""Seed catalog for the Day 1 mock.

These are placeholder assets with fictional creators so the frontend can be
built against the API contract. Real catalog data (task T-12) replaces this
list later; the response shape must not change.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from decimal import Decimal


def _hash(seed: str) -> str:
    return "sha256:" + hashlib.sha256(seed.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Asset:
    id: str
    title: str
    creator_name: str
    category: str
    price_xlm: Decimal
    commercial_use_allowed: bool
    attribution_required: bool
    licence_days: int
    preview_url: str
    file_hash: str
    # Internal only: used by the agent to rank relevance. Never serialised,
    # so the API response stays exactly in the contract shape.
    tags: tuple[str, ...] = field(default=())

    def to_contract(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "creator_name": self.creator_name,
            "category": self.category,
            "price_xlm": f"{self.price_xlm:.2f}",
            "commercial_use_allowed": self.commercial_use_allowed,
            "attribution_required": self.attribution_required,
            "licence_days": self.licence_days,
            "preview_url": self.preview_url,
            "file_hash": self.file_hash,
        }


ASSETS: list[Asset] = [
    Asset(
        id="asset_001",
        title="Lagos skyline at dusk",
        creator_name="Ada Creator",
        category="photo",
        price_xlm=Decimal("0.50"),
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=30,
        preview_url="/previews/asset_001.jpg",
        file_hash=_hash("rights402-seed-asset_001"),
        tags=("lagos", "skyline", "city", "nigeria", "web3", "fintech"),
    ),
    Asset(
        id="asset_002",
        title="Personal sketchbook page",
        creator_name="Bola Sketches",
        category="illustration",
        price_xlm=Decimal("0.10"),
        # Cheapest asset in the catalog, but personal use only: the agent
        # must reject it for commercial tasks. This is a demo failure case.
        commercial_use_allowed=False,
        attribution_required=True,
        licence_days=14,
        preview_url="/previews/asset_002.jpg",
        file_hash=_hash("rights402-seed-asset_002"),
        tags=("sketch", "drawing", "art", "nigeria", "web3"),
    ),
    Asset(
        id="asset_003",
        title="Premium aerial shot of Lekki bridge",
        creator_name="Chidi Aerials",
        category="photo",
        price_xlm=Decimal("5.00"),
        # Commercially licensed but priced to be over a typical demo budget:
        # the agent must reject it as over budget.
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=90,
        preview_url="/previews/asset_003.jpg",
        file_hash=_hash("rights402-seed-asset_003"),
        tags=("lagos", "aerial", "bridge", "city", "premium"),
    ),
    Asset(
        id="asset_004",
        title="Young builders at a Lagos hackathon",
        creator_name="Ada Creator",
        category="photo",
        price_xlm=Decimal("0.80"),
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=30,
        preview_url="/previews/asset_004.jpg",
        file_hash=_hash("rights402-seed-asset_004"),
        tags=("hackathon", "builders", "web3", "nigeria", "young", "tech"),
    ),
    Asset(
        id="asset_005",
        title="Market women of Balogun, editorial series",
        creator_name="Funmi Frames",
        category="photo",
        price_xlm=Decimal("1.20"),
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=60,
        preview_url="/previews/asset_005.jpg",
        file_hash=_hash("rights402-seed-asset_005"),
        tags=("market", "lagos", "editorial", "culture", "nigeria"),
    ),
    Asset(
        id="asset_006",
        title="Afrobeats stage lights, live set",
        creator_name="Tayo Live",
        category="photo",
        price_xlm=Decimal("0.65"),
        commercial_use_allowed=True,
        attribution_required=False,
        licence_days=30,
        preview_url="/previews/asset_006.jpg",
        file_hash=_hash("rights402-seed-asset_006"),
        tags=("music", "afrobeats", "concert", "stage", "night"),
    ),
    Asset(
        id="asset_007",
        title="Short explainer script: what is a stablecoin",
        creator_name="Kemi Writes",
        category="text",
        price_xlm=Decimal("0.35"),
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=180,
        preview_url="/previews/asset_007.txt",
        file_hash=_hash("rights402-seed-asset_007"),
        tags=("stablecoin", "crypto", "explainer", "web3", "fintech", "script"),
    ),
    Asset(
        id="asset_008",
        title="Drone pass over Niger Delta creeks",
        creator_name="Chidi Aerials",
        category="video",
        price_xlm=Decimal("2.50"),
        commercial_use_allowed=True,
        attribution_required=True,
        licence_days=45,
        preview_url="/previews/asset_008.mp4",
        file_hash=_hash("rights402-seed-asset_008"),
        tags=("drone", "niger", "delta", "energy", "aerial", "video"),
    ),
]

ASSETS_BY_ID: dict[str, Asset] = {asset.id: asset for asset in ASSETS}
