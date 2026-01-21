import React from "react";
import type { EnrichedCard } from "../lib/types";
import { colorBucket, primaryType, type ColorBucket, type TypeBucket } from "../lib/analytics";

type Props = {
  cards: EnrichedCard[];
  selectedColors: Set<ColorBucket>;
  selectedSets: Set<string>;
  selectedTypes: Set<TypeBucket>;
  onChange: (next: {
    selectedColors: Set<ColorBucket>;
    selectedSets: Set<string>;
    selectedTypes: Set<TypeBucket>;
  }) => void;
  onReset: () => void;
};

const COLOR_OPTIONS: ColorBucket[] = ["W", "U", "B", "R", "G", "colorless", "multicolor"];
const TYPE_OPTIONS: TypeBucket[] = [
  "creatures",
  "instants",
  "sorceries",
  "artifacts",
  "enchantments",
  "planeswalkers",
  "lands",
  "other",
];

function ToggleList<T extends string>(props: {
  options: T[];
  selected: Set<T>;
  label: string;
  render?: (v: T) => string;
  onToggle: (v: T) => void;
}) {
  return (
    <div className="panel">
      <div style={{ fontWeight: 650, marginBottom: 10 }}>{props.label}</div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {props.options.map((opt) => {
          const isOn = props.selected.has(opt);
          return (
            <button
              key={opt}
              className={"btn" + (isOn ? " primary" : "")}
              onClick={() => props.onToggle(opt)}
              type="button"
            >
              {props.render ? props.render(opt) : opt}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default function FiltersPanel({
  cards,
  selectedColors,
  selectedSets,
  selectedTypes,
  onChange,
  onReset,
}: Props) {
  const setCodes = React.useMemo(() => {
    const s = new Set<string>();
    for (const c of cards) s.add(c.set_code);
    return Array.from(s).sort();
  }, [cards]);

  const toggle = <T extends string>(set: Set<T>, v: T) => {
    const next = new Set(set);
    if (next.has(v)) next.delete(v);
    else next.add(v);
    return next;
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="panel">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
          <div>
            <div style={{ fontWeight: 650 }}>Filters</div>
            <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
              Filters are applied client-side and recompute analytics instantly.
            </div>
          </div>
          <button className="btn" onClick={onReset} type="button">
            Reset
          </button>
        </div>
      </div>

      <ToggleList<ColorBucket>
        label="Color"
        options={COLOR_OPTIONS}
        selected={selectedColors}
        render={(v) =>
          v === "colorless" ? "Colorless" : v === "multicolor" ? "Multicolor" : v
        }
        onToggle={(v) =>
          onChange({
            selectedColors: toggle(selectedColors, v),
            selectedSets,
            selectedTypes,
          })
        }
      />

      <ToggleList<TypeBucket>
        label="Card type"
        options={TYPE_OPTIONS}
        selected={selectedTypes}
        render={(v) => v[0].toUpperCase() + v.slice(1)}
        onToggle={(v) =>
          onChange({
            selectedColors,
            selectedSets,
            selectedTypes: toggle(selectedTypes, v),
          })
        }
      />

      <div className="panel">
        <div style={{ fontWeight: 650, marginBottom: 10 }}>Set</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, maxHeight: 240, overflow: "auto" }}>
          {setCodes.map((setCode) => {
            const isOn = selectedSets.has(setCode);
            return (
              <button
                key={setCode}
                className={"btn" + (isOn ? " primary" : "")}
                onClick={() =>
                  onChange({
                    selectedColors,
                    selectedSets: toggle(selectedSets, setCode),
                    selectedTypes,
                  })
                }
                type="button"
                title={setCode}
              >
                {setCode}
              </button>
            );
          })}
        </div>
        <div className="muted" style={{ fontSize: 12, marginTop: 10 }}>
          Showing {setCodes.length} sets in this import.
        </div>
      </div>
    </div>
  );
}

