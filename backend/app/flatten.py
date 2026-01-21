from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .schemas import EnrichedCard


# A practical (not exhaustive) race/class split for analytics.
# Anything not in either list will only appear in `creature_subtypes`.
CREATURE_RACES = {
    "Human",
    "Elf",
    "Goblin",
    "Zombie",
    "Vampire",
    "Merfolk",
    "Spirit",
    "Angel",
    "Demon",
    "Dragon",
    "Beast",
    "Cat",
    "Dog",
    "Rat",
    "Squirrel",
    "Sliver",
    "Elemental",
    "Golem",
    "Construct",
    "Thopter",
    "Giants",
    "Giant",
    "Faerie",
    "Kithkin",
    "Kor",
    "Vedalken",
    "Aetherborn",
    "Phyrexian",
    "Hydra",
    "Fungus",
    "Dinosaur",
    "Zombie",
    "Skeleton",
    "Wizard",  # can be class; kept here only if user wants "tribal" style stats
}

CREATURE_CLASSES = {
    "Warrior",
    "Wizard",
    "Cleric",
    "Rogue",
    "Soldier",
    "Shaman",
    "Druid",
    "Knight",
    "Pirate",
    "Assassin",
    "Advisor",
    "Artificer",
    "Berserker",
    "Ranger",
    "Monk",
    "Scout",
    "Samurai",
    "Warlock",
    "Ninja",
    "Rebel",
    "Ally",
    "Hero",
    "Mercenary",
    "Minion",
    "Pilot",
}


def _union_list(card: Dict[str, Any], field: str) -> List[str]:
    if isinstance(card.get(field), list):
        return [str(x) for x in (card.get(field) or [])]
    faces = card.get("card_faces") or []
    seen: set[str] = set()
    out: List[str] = []
    for f in faces:
        for v in (f.get(field) or []) if isinstance(f, dict) else []:
            s = str(v)
            if s not in seen:
                seen.add(s)
                out.append(s)
    return out


def _best_mana_cost(card: Dict[str, Any]) -> Optional[str]:
    if card.get("mana_cost"):
        return str(card["mana_cost"])
    faces = card.get("card_faces") or []
    if not faces:
        return None
    costs = [str(f.get("mana_cost") or "").strip() for f in faces if isinstance(f, dict)]
    costs = [c for c in costs if c]
    if not costs:
        return None
    return " // ".join(costs)


def _is_creature(type_line: str) -> bool:
    return "Creature" in (type_line or "")


def _split_type_line(type_line: str) -> Tuple[str, List[str]]:
    """
    Returns (left, right_subtypes).
    type_line example: "Creature — Human Warrior"
    """
    if not type_line:
        return "", []
    if "—" not in type_line:
        return type_line.strip(), []
    left, right = type_line.split("—", 1)
    left = left.strip()
    right = right.strip()
    if not right:
        return left, []
    # Naive split: most subtypes are single tokens; handle known multiword type.
    tokens = right.split()
    out: List[str] = []
    i = 0
    while i < len(tokens):
        if i + 1 < len(tokens) and tokens[i] == "Time" and tokens[i + 1] == "Lord":
            out.append("Time Lord")
            i += 2
            continue
        out.append(tokens[i])
        i += 1
    return left, out


def _race_class_split(subtypes: List[str]) -> Tuple[List[str], List[str]]:
    races: List[str] = []
    classes: List[str] = []
    for st in subtypes:
        if st in CREATURE_RACES:
            races.append(st)
        if st in CREATURE_CLASSES:
            classes.append(st)
    return races, classes


def flatten_scryfall_card(card: Dict[str, Any], *, quantity: int) -> EnrichedCard:
    name = str(card.get("name") or "")
    scryfall_id = str(card.get("id") or "")
    oracle_id = card.get("oracle_id")
    if oracle_id is not None:
        oracle_id = str(oracle_id)

    layout = str(card.get("layout") or "unknown")
    set_code = str(card.get("set") or "")
    set_name = str(card.get("set_name") or "")
    collector_number = str(card.get("collector_number") or "")
    rarity = str(card.get("rarity") or "unknown")

    type_line = str(card.get("type_line") or "")
    colors = _union_list(card, "colors")
    color_identity = _union_list(card, "color_identity")
    mana_cost = _best_mana_cost(card)

    cmc_val = card.get("cmc")
    cmc = float(cmc_val) if isinstance(cmc_val, (int, float)) else None

    legalities = card.get("legalities")
    if not isinstance(legalities, dict):
        legalities = None
    else:
        legalities = {str(k): str(v) for k, v in legalities.items()}

    is_creature = _is_creature(type_line)
    _, subtypes = _split_type_line(type_line)
    creature_subtypes = subtypes if is_creature else []
    races, classes = _race_class_split(creature_subtypes) if is_creature else ([], [])

    return EnrichedCard(
        quantity=quantity,
        name=name,
        scryfall_id=scryfall_id,
        oracle_id=oracle_id,
        layout=layout,
        set_code=set_code,
        set_name=set_name,
        collector_number=collector_number,
        rarity=rarity,
        mana_cost=mana_cost,
        cmc=cmc,
        type_line=type_line,
        colors=colors,
        color_identity=color_identity,
        legalities=legalities,
        is_creature=is_creature,
        creature_subtypes=creature_subtypes,
        creature_races=races,
        creature_classes=classes,
    )

