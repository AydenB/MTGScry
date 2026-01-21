import type { AnalyticsSnapshot, EnrichedCard } from "./types";

const WUBRG = ["W", "U", "B", "R", "G"] as const;

export type ColorBucket = (typeof WUBRG)[number] | "colorless" | "multicolor";
export type TypeBucket =
  | "creatures"
  | "instants"
  | "sorceries"
  | "artifacts"
  | "enchantments"
  | "planeswalkers"
  | "lands"
  | "other";

export function colorBucket(ci: string[]): ColorBucket {
  const filtered = ci.filter((c) => WUBRG.includes(c as any));
  if (filtered.length === 0) return "colorless";
  if (filtered.length === 1) return filtered[0] as any;
  return "multicolor";
}

export function overlapKey(ci: string[]): string {
  const s = new Set(ci.filter((c) => WUBRG.includes(c as any)));
  const sorted = WUBRG.filter((c) => s.has(c));
  return sorted.length ? sorted.join("") : "C";
}

export function primaryType(typeLine: string): TypeBucket {
  const tl = typeLine ?? "";
  if (tl.includes("Land")) return "lands";
  if (tl.includes("Creature")) return "creatures";
  if (tl.includes("Planeswalker")) return "planeswalkers";
  if (tl.includes("Instant")) return "instants";
  if (tl.includes("Sorcery")) return "sorceries";
  if (tl.includes("Artifact")) return "artifacts";
  if (tl.includes("Enchantment")) return "enchantments";
  return "other";
}

function manaBin(cmc: number): string {
  if (cmc >= 7) return "7+";
  return String(Math.floor(cmc));
}

export function computeAnalytics(cards: EnrichedCard[]): AnalyticsSnapshot {
  const totalCards = cards.reduce((acc, c) => acc + (c.quantity ?? 0), 0);

  const colors: Record<string, number> = {
    W: 0,
    U: 0,
    B: 0,
    R: 0,
    G: 0,
    colorless: 0,
    multicolor: 0,
  };
  const types: Record<string, number> = {
    creatures: 0,
    instants: 0,
    sorceries: 0,
    artifacts: 0,
    enchantments: 0,
    planeswalkers: 0,
    lands: 0,
    other: 0,
  };

  const sets: Record<string, number> = {};
  const rarities: Record<string, number> = {};
  const overlaps: Record<string, number> = {};
  const manaCurve: Record<string, number> = { "0": 0, "1": 0, "2": 0, "3": 0, "4": 0, "5": 0, "6": 0, "7+": 0 };

  const subtypes: Record<string, number> = {};
  const races: Record<string, number> = {};
  const classes: Record<string, number> = {};

  const trackedFormats = ["commander", "modern", "pioneer", "standard", "legacy", "vintage", "pauper"] as const;
  const formatLegalities: Record<string, Record<string, number>> = {};

  for (const c of cards) {
    const qty = c.quantity ?? 0;

    colors[colorBucket(c.color_identity)] += qty;
    types[primaryType(c.type_line)] += qty;

    sets[c.set_code] = (sets[c.set_code] ?? 0) + qty;
    rarities[c.rarity] = (rarities[c.rarity] ?? 0) + qty;
    overlaps[overlapKey(c.color_identity)] = (overlaps[overlapKey(c.color_identity)] ?? 0) + qty;

    if (typeof c.cmc === "number") {
      manaCurve[manaBin(c.cmc)] = (manaCurve[manaBin(c.cmc)] ?? 0) + qty;
    }

    if (c.is_creature) {
      for (const st of c.creature_subtypes ?? []) subtypes[st] = (subtypes[st] ?? 0) + qty;
      for (const st of c.creature_races ?? []) races[st] = (races[st] ?? 0) + qty;
      for (const st of c.creature_classes ?? []) classes[st] = (classes[st] ?? 0) + qty;
    }

    if (c.legalities) {
      for (const fmt of trackedFormats) {
        const status = c.legalities[fmt];
        if (!status) continue;
        formatLegalities[fmt] ??= {};
        formatLegalities[fmt][status] = (formatLegalities[fmt][status] ?? 0) + qty;
      }
    }
  }

  const top = <T extends string>(m: Record<string, number>, keyName: T) =>
    Object.entries(m)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([k, v]) => ({ [keyName]: k, quantity: v })) as any;

  return {
    totals: { unique_cards: cards.length, total_cards: totalCards },
    colors,
    types,
    sets: Object.fromEntries(Object.entries(sets).sort((a, b) => b[1] - a[1])),
    rarities: Object.fromEntries(Object.entries(rarities).sort((a, b) => b[1] - a[1])),
    creatures: {
      top_subtypes: top(subtypes, "subtype"),
      top_races: top(races, "race"),
      top_classes: top(classes, "class"),
    },
    mana_curve: manaCurve,
    color_identity_overlaps: Object.fromEntries(Object.entries(overlaps).sort((a, b) => b[1] - a[1])),
    format_legalities: formatLegalities,
  };
}

