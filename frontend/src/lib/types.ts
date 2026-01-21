export type RowError = {
  row_number: number;
  message: string;
  raw: Record<string, unknown>;
};

export type EnrichedCard = {
  quantity: number;
  name: string;
  scryfall_id: string;
  oracle_id?: string | null;

  layout: string;
  set_code: string;
  set_name: string;
  collector_number: string;
  rarity: string;

  mana_cost?: string | null;
  cmc?: number | null;
  type_line: string;
  colors: string[];
  color_identity: string[];
  legalities?: Record<string, string> | null;

  is_creature: boolean;
  creature_subtypes: string[];
  creature_races: string[];
  creature_classes: string[];
};

export type AnalyticsSnapshot = {
  totals: { unique_cards: number; total_cards: number };
  colors: Record<string, number>;
  types: Record<string, number>;
  sets: Record<string, number>;
  rarities: Record<string, number>;
  creatures: {
    top_subtypes: Array<{ subtype: string; quantity: number }>;
    top_races: Array<{ race: string; quantity: number }>;
    top_classes: Array<{ class: string; quantity: number }>;
  };
  mana_curve?: Record<string, number> | null;
  color_identity_overlaps?: Record<string, number> | null;
  format_legalities?: Record<string, Record<string, number>> | null;
};

export type ImportResponse = {
  cards: EnrichedCard[];
  analytics: AnalyticsSnapshot;
  errors: RowError[];
};

