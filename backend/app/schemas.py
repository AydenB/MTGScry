from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class RowError(BaseModel):
    row_number: int
    message: str
    raw: Dict[str, Any] = Field(default_factory=dict)


class CollectionRow(BaseModel):
    row_number: int
    name: str
    quantity: int
    set_code: Optional[str] = None
    collector_number: Optional[str] = None


class CardLookup(BaseModel):
    """Represents how we intend to look up a card on Scryfall."""

    name: str
    normalized_name: str
    set_code: Optional[str] = None
    collector_number: Optional[str] = None

    def cache_key(self) -> str:
        if self.set_code and self.collector_number:
            return f"setcn:{self.set_code.lower().strip()}:{self.collector_number.strip()}"
        # For named lookups, key on normalized name plus optional set preference.
        if self.set_code:
            return f"name:{self.normalized_name}|set:{self.set_code.lower().strip()}"
        return f"name:{self.normalized_name}"


class EnrichedCard(BaseModel):
    # quantity + identity
    quantity: int
    name: str
    scryfall_id: str
    oracle_id: Optional[str] = None

    # print info
    layout: str
    set_code: str
    set_name: str
    collector_number: str
    rarity: str

    # rules-ish
    mana_cost: Optional[str] = None
    cmc: Optional[float] = None
    type_line: str
    colors: List[str] = Field(default_factory=list)
    color_identity: List[str] = Field(default_factory=list)
    legalities: Optional[Dict[str, str]] = None

    # creature analytics helpers
    is_creature: bool
    creature_subtypes: List[str] = Field(default_factory=list)
    creature_races: List[str] = Field(default_factory=list)
    creature_classes: List[str] = Field(default_factory=list)


class AnalyticsTotals(BaseModel):
    unique_cards: int
    total_cards: int


class AnalyticsSnapshot(BaseModel):
    totals: AnalyticsTotals
    colors: Dict[str, int]
    types: Dict[str, int]
    sets: Dict[str, int]
    rarities: Dict[str, int]
    creatures: Dict[str, Any]
    mana_curve: Optional[Dict[str, int]] = None
    color_identity_overlaps: Optional[Dict[str, int]] = None
    format_legalities: Optional[Dict[str, Dict[str, int]]] = None


class ImportResponse(BaseModel):
    cards: List[EnrichedCard]
    analytics: AnalyticsSnapshot
    errors: List[RowError] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok"]

