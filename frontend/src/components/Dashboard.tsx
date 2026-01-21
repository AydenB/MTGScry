import React from "react";
import type { EnrichedCard, ImportResponse } from "../lib/types";
import { computeAnalytics, colorBucket, primaryType, type ColorBucket, type TypeBucket } from "../lib/analytics";
import FiltersPanel from "./FiltersPanel";
import { BarDist, ColorPie, FormatLegalities, ManaCurve } from "./Charts";

type Props = {
  data: ImportResponse;
  onClear: () => void;
};

function Kpis(props: { analytics: ReturnType<typeof computeAnalytics> }) {
  const a = props.analytics;
  return (
    <div className="kpis">
      <div className="kpi">
        <div className="label">Total cards</div>
        <div className="value">{a.totals.total_cards}</div>
      </div>
      <div className="kpi">
        <div className="label">Unique printings</div>
        <div className="value">{a.totals.unique_cards}</div>
      </div>
      <div className="kpi">
        <div className="label">Sets</div>
        <div className="value">{Object.keys(a.sets).length}</div>
      </div>
      <div className="kpi">
        <div className="label">Creatures</div>
        <div className="value">{a.types.creatures ?? 0}</div>
      </div>
    </div>
  );
}

function applyFilters(
  cards: EnrichedCard[],
  filters: { colors: Set<ColorBucket>; sets: Set<string>; types: Set<TypeBucket> },
) {
  return cards.filter((c) => {
    if (filters.colors.size > 0 && !filters.colors.has(colorBucket(c.color_identity))) return false;
    if (filters.sets.size > 0 && !filters.sets.has(c.set_code)) return false;
    if (filters.types.size > 0 && !filters.types.has(primaryType(c.type_line))) return false;
    return true;
  });
}

export default function Dashboard({ data, onClear }: Props) {
  const [filters, setFilters] = React.useState<{
    colors: Set<ColorBucket>;
    sets: Set<string>;
    types: Set<TypeBucket>;
  }>({
    colors: new Set(),
    sets: new Set(),
    types: new Set(),
  });

  const filteredCards = React.useMemo(() => applyFilters(data.cards, filters), [data.cards, filters]);
  const analytics = React.useMemo(() => computeAnalytics(filteredCards), [filteredCards]);

  return (
    <div className="grid">
      <FiltersPanel
        cards={data.cards}
        selectedColors={filters.colors}
        selectedSets={filters.sets}
        selectedTypes={filters.types}
        onChange={(next) => setFilters({ colors: next.selectedColors, sets: next.selectedSets, types: next.selectedTypes })}
        onReset={() => setFilters({ colors: new Set(), sets: new Set(), types: new Set() })}
      />

      <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div className="panel">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div>
              <div style={{ fontWeight: 650 }}>Dashboard</div>
              <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                Showing {filteredCards.length} unique printings after filters.
              </div>
            </div>
            <button className="btn" onClick={onClear} type="button">
              Import a different CSV
            </button>
          </div>
        </div>

        <Kpis analytics={analytics} />

        <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 14 }}>
          <ColorPie data={analytics.colors} />
          <BarDist title="Card type distribution" data={analytics.types} />
          <BarDist title="Rarity distribution" data={analytics.rarities} />
          <BarDist title="Set distribution (top 12)" data={analytics.sets} limit={12} />
          {analytics.mana_curve ? <ManaCurve data={analytics.mana_curve} /> : null}
          <FormatLegalities data={analytics.format_legalities} />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 14 }}>
          <div className="panel">
            <div style={{ fontWeight: 650, marginBottom: 10 }}>Top creature subtypes (by quantity)</div>
            <table className="table">
              <thead>
                <tr>
                  <th>Subtype</th>
                  <th style={{ width: 120 }}>Quantity</th>
                </tr>
              </thead>
              <tbody>
                {(analytics.creatures.top_subtypes ?? []).map((r) => (
                  <tr key={r.subtype}>
                    <td>{r.subtype}</td>
                    <td>{r.quantity}</td>
                  </tr>
                ))}
                {analytics.creatures.top_subtypes?.length ? null : (
                  <tr>
                    <td className="muted" colSpan={2}>
                      No creature subtypes found in the filtered selection.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 14 }}>
            <div className="panel">
              <div style={{ fontWeight: 650, marginBottom: 10 }}>Top creature “races” (heuristic)</div>
              <table className="table">
                <thead>
                  <tr>
                    <th>Race</th>
                    <th style={{ width: 120 }}>Quantity</th>
                  </tr>
                </thead>
                <tbody>
                  {(analytics.creatures.top_races ?? []).map((r) => (
                    <tr key={r.race}>
                      <td>{r.race}</td>
                      <td>{r.quantity}</td>
                    </tr>
                  ))}
                  {analytics.creatures.top_races?.length ? null : (
                    <tr>
                      <td className="muted" colSpan={2}>
                        No race-type creature subtypes found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="panel">
              <div style={{ fontWeight: 650, marginBottom: 10 }}>Top creature “classes” (heuristic)</div>
              <table className="table">
                <thead>
                  <tr>
                    <th>Class</th>
                    <th style={{ width: 120 }}>Quantity</th>
                  </tr>
                </thead>
                <tbody>
                  {(analytics.creatures.top_classes ?? []).map((r) => (
                    <tr key={r.class}>
                      <td>{r.class}</td>
                      <td>{r.quantity}</td>
                    </tr>
                  ))}
                  {analytics.creatures.top_classes?.length ? null : (
                    <tr>
                      <td className="muted" colSpan={2}>
                        No class-type creature subtypes found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="panel">
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "baseline" }}>
            <div style={{ fontWeight: 650 }}>Cards (first 50)</div>
            <div className="muted" style={{ fontSize: 12 }}>
              Quantity-weighted analytics; table is printings.
            </div>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Name</th>
                <th style={{ width: 90 }}>Qty</th>
                <th style={{ width: 110 }}>Set</th>
                <th style={{ width: 120 }}>Color ID</th>
                <th>Type</th>
              </tr>
            </thead>
            <tbody>
              {filteredCards.slice(0, 50).map((c) => (
                <tr key={c.scryfall_id}>
                  <td>{c.name}</td>
                  <td>{c.quantity}</td>
                  <td title={c.set_name}>
                    {c.set_code} #{c.collector_number}
                  </td>
                  <td>{(c.color_identity ?? []).join("") || "C"}</td>
                  <td className="muted">{c.type_line}</td>
                </tr>
              ))}
              {filteredCards.length ? null : (
                <tr>
                  <td className="muted" colSpan={5}>
                    No cards match the current filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data.errors?.length ? (
          <div className="panel">
            <div style={{ fontWeight: 650, marginBottom: 10 }}>Import warnings</div>
            <div className="muted" style={{ fontSize: 13, marginBottom: 10 }}>
              Rows that couldn’t be parsed or matched on Scryfall are listed here.
            </div>
            <table className="table">
              <thead>
                <tr>
                  <th>Row</th>
                  <th>Message</th>
                </tr>
              </thead>
              <tbody>
                {data.errors.slice(0, 50).map((e, idx) => (
                  <tr key={idx}>
                    <td>{e.row_number}</td>
                    <td>{e.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.errors.length > 50 ? (
              <div className="muted" style={{ fontSize: 12, marginTop: 10 }}>
                Showing first 50 of {data.errors.length} warnings.
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}

