from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Tuple

from .schemas import AnalyticsSnapshot, AnalyticsTotals, EnrichedCard


WUBRG_ORDER = ["W", "U", "B", "R", "G"]


def _color_bucket(color_identity: List[str]) -> str:
    ci = [c for c in color_identity if c in set(WUBRG_ORDER)]
    if len(ci) == 0:
        return "colorless"
    if len(ci) == 1:
        return ci[0]
    return "multicolor"


def _overlap_key(color_identity: List[str]) -> str:
    ci = [c for c in color_identity if c in set(WUBRG_ORDER)]
    ci_sorted = [c for c in WUBRG_ORDER if c in set(ci)]
    return "".join(ci_sorted) if ci_sorted else "C"


def _primary_type(type_line: str) -> str:
    tl = type_line or ""
    # precedence to make a partitioning distribution (no double counting)
    if "Land" in tl:
        return "lands"
    if "Creature" in tl:
        return "creatures"
    if "Planeswalker" in tl:
        return "planeswalkers"
    if "Instant" in tl:
        return "instants"
    if "Sorcery" in tl:
        return "sorceries"
    if "Artifact" in tl:
        return "artifacts"
    if "Enchantment" in tl:
        return "enchantments"
    return "other"


def _mana_bin(cmc: float) -> str:
    if cmc >= 7:
        return "7+"
    # Scryfall cmc can be fractional in weird cases; bin by floor-ish int.
    i = int(cmc)
    return str(i)


def compute_analytics(cards: List[EnrichedCard]) -> AnalyticsSnapshot:
    total_cards = sum(c.quantity for c in cards)
    totals = AnalyticsTotals(unique_cards=len(cards), total_cards=total_cards)

    colors: Dict[str, int] = {k: 0 for k in ["W", "U", "B", "R", "G", "colorless", "multicolor"]}
    types: Dict[str, int] = {
        "creatures": 0,
        "instants": 0,
        "sorceries": 0,
        "artifacts": 0,
        "enchantments": 0,
        "planeswalkers": 0,
        "lands": 0,
        "other": 0,
    }

    sets: Dict[str, int] = defaultdict(int)
    rarities: Dict[str, int] = defaultdict(int)

    subtype_counts: Dict[str, int] = defaultdict(int)
    race_counts: Dict[str, int] = defaultdict(int)
    class_counts: Dict[str, int] = defaultdict(int)

    mana_curve: Dict[str, int] = {k: 0 for k in ["0", "1", "2", "3", "4", "5", "6", "7+"]}
    overlaps: Dict[str, int] = defaultdict(int)
    format_legalities: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    tracked_formats = [
        "commander",
        "modern",
        "pioneer",
        "standard",
        "legacy",
        "vintage",
        "pauper",
    ]

    for c in cards:
        qty = int(c.quantity)

        colors[_color_bucket(c.color_identity)] += qty
        types[_primary_type(c.type_line)] += qty
        sets[c.set_code] += qty
        rarities[c.rarity] += qty
        overlaps[_overlap_key(c.color_identity)] += qty

        if c.cmc is not None:
            mana_curve[_mana_bin(float(c.cmc))] += qty

        if c.is_creature:
            for st in c.creature_subtypes:
                subtype_counts[st] += qty
            for st in c.creature_races:
                race_counts[st] += qty
            for st in c.creature_classes:
                class_counts[st] += qty

        if c.legalities:
            for fmt in tracked_formats:
                status = c.legalities.get(fmt)
                if status:
                    format_legalities[fmt][status] += qty

    top_subtypes = [
        {"subtype": st, "quantity": q}
        for st, q in sorted(subtype_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_races = [
        {"race": st, "quantity": q}
        for st, q in sorted(race_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_classes = [
        {"class": st, "quantity": q}
        for st, q in sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    creatures = {
        "top_subtypes": top_subtypes,
        "top_races": top_races,
        "top_classes": top_classes,
    }

    # Sort maps for stable UI output (frontend can re-sort).
    sets_sorted = dict(sorted(sets.items(), key=lambda x: x[1], reverse=True))
    rarities_sorted = dict(sorted(rarities.items(), key=lambda x: x[1], reverse=True))
    overlaps_sorted = dict(sorted(overlaps.items(), key=lambda x: x[1], reverse=True))
    format_legalities_sorted = {
        fmt: dict(sorted(statuses.items(), key=lambda x: x[1], reverse=True))
        for fmt, statuses in format_legalities.items()
    }

    return AnalyticsSnapshot(
        totals=totals,
        colors=colors,
        types=types,
        sets=sets_sorted,
        rarities=rarities_sorted,
        creatures=creatures,
        mana_curve=mana_curve,
        color_identity_overlaps=overlaps_sorted,
        format_legalities=format_legalities_sorted,
    )

