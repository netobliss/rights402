"""Seed catalog for the Day 1 mock.

These are placeholder assets with fictional creators so the frontend can be
built against the API contract. Real catalog data (task T-12) replaces this
list later; the response shape must not change.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path


def content_hash(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _hash(seed: str) -> str:
    return content_hash(seed.encode("utf-8"))


def _file_bytes(name: str) -> bytes:
    """Delivered bytes for a real catalog file in backend/assets/.

    Class example: a function returning the file's bytes, or b"" if the
    file is missing — in which case hash verification refuses the asset
    instead of licensing something we cannot deliver.
    """
    path = Path(__file__).resolve().parent.parent / "assets" / name
    return path.read_bytes() if path.exists() else b""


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
    # Sampling/remix permission is separate from commercial use: a creator
    # may allow a track in a monetised video but not allow it to be sampled
    # into a new song. Default False keeps existing assets non-derivative.
    derivative_use_allowed: bool = False
    # Internal only, never serialised (contract shape must not change):
    # - content: the delivered file bytes for seed assets; its sha256 must
    #   match file_hash or the agent refuses to license (hash check).
    # - creator_address: payout address; None falls back to the demo
    #   CREATOR_PUBLIC_KEY in .env until real catalog data lands (T-12).
    # - tags: relevance ranking.
    content: bytes = field(default=b"", repr=False)
    creator_address: str | None = None
    tags: tuple[str, ...] = field(default=())

    def to_contract(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "creator_name": self.creator_name,
            "category": self.category,
            "price_xlm": f"{self.price_xlm:.2f}",
            "commercial_use_allowed": self.commercial_use_allowed,
            "derivative_use_allowed": self.derivative_use_allowed,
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
        content=b"rights402-seed-asset_001 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_001 delivered file bytes"),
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
        content=b"rights402-seed-asset_002 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_002 delivered file bytes"),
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
        content=b"rights402-seed-asset_003 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_003 delivered file bytes"),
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
        content=b"rights402-seed-asset_004 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_004 delivered file bytes"),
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
        content=b"rights402-seed-asset_005 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_005 delivered file bytes"),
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
        content=b"rights402-seed-asset_006 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_006 delivered file bytes"),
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
        content=b"rights402-seed-asset_007 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_007 delivered file bytes"),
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
        content=b"rights402-seed-asset_008 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_008 delivered file bytes"),
        tags=("drone", "niger", "delta", "energy", "aerial", "video"),
    ),
    Asset(
        id="asset_009",
        title="Afrobeat guitar loop, listen/use only",
        creator_name="Sola Strings",
        category="music",
        price_xlm=Decimal("0.25"),
        commercial_use_allowed=True,
        # Cheap and commercial, but sampling is not licensed. A creator's
        # agent must reject it when derivative use is required.
        derivative_use_allowed=False,
        attribution_required=True,
        licence_days=90,
        preview_url="/previews/asset_009.mp3",
        content=b"rights402-seed-asset_009 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_009 delivered file bytes"),
        tags=("afrobeat", "afrobeats", "loop", "sample", "song", "music", "guitar"),
    ),
    Asset(
        id="asset_010",
        title="Afrobeat drum-and-bass loop, sampling allowed",
        creator_name="Nia Grooves",
        category="music",
        price_xlm=Decimal("1.50"),
        commercial_use_allowed=True,
        derivative_use_allowed=True,
        attribution_required=True,
        licence_days=365,
        preview_url="/previews/asset_010.mp3",
        content=b"rights402-seed-asset_010 delivered file bytes",
        file_hash=_hash("rights402-seed-asset_010 delivered file bytes"),
        tags=("afrobeat", "afrobeats", "music", "drums", "bass"),
    ),
    Asset(
        id="asset_011",
        title="Monica Money Groove (30s sample loop)",
        creator_name="Lulu",
        category="music",
        price_xlm=Decimal("0.80"),
        commercial_use_allowed=True,
        # Hero asset for the sampling demo: Lulu gave permission for the
        # demo and public repo (21 Dec 2026). Sampling/remix is licensed.
        derivative_use_allowed=True,
        attribution_required=True,
        licence_days=365,
        preview_url="/previews/monica-money-groove-30s-loop.wav",
        content=_file_bytes("monica-money-groove-30s-loop.wav"),
        file_hash="sha256:fe5d9a6b3de226df5faf9b3e0564706c6668a2278bd2ad3dcb5b59e743e83797",
        tags=("loop", "sample", "song", "music", "groove", "monica"),
    ),
    Asset(
        id="asset_012",
        title="Lagos shopfront at golden hour (demo asset)",
        creator_name="Rights402 Demo Studio",
        category="photo",
        price_xlm=Decimal("0.70"),
        commercial_use_allowed=True,
        derivative_use_allowed=False,
        attribution_required=True,
        licence_days=90,
        preview_url="/previews/lagos-shopfront-golden-hour.webp",
        content=_file_bytes("lagos-shopfront-golden-hour.webp"),
        file_hash="sha256:6c7c504e5074951f9bebc625ab4b37b7fc5710059bb7a06f87bee47c824e7a7f",
        tags=("brand", "campaign", "photo", "lagos", "street", "shopfront"),
    ),
]

ASSETS_BY_ID: dict[str, Asset] = {asset.id: asset for asset in ASSETS}
