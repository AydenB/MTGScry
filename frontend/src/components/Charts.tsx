import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type KV = { key: string; value: number };

function toKv(obj: Record<string, number> | undefined | null, limit?: number): KV[] {
  const entries = Object.entries(obj ?? {}).filter(([, v]) => typeof v === "number" && v > 0);
  entries.sort((a, b) => b[1] - a[1]);
  return (limit ? entries.slice(0, limit) : entries).map(([key, value]) => ({ key, value }));
}

const COLOR_MAP: Record<string, string> = {
  W: "#f8fafc",
  U: "#60a5fa",
  B: "#a78bfa",
  R: "#fb7185",
  G: "#34d399",
  colorless: "#94a3b8",
  multicolor: "#fbbf24",
};

export function ColorPie(props: { data: Record<string, number> }) {
  const data = toKv(props.data);
  return (
    <div className="panel">
      <div style={{ fontWeight: 650, marginBottom: 10 }}>Color distribution</div>
      <div style={{ width: "100%", height: 260 }}>
        <ResponsiveContainer>
          <PieChart>
            <Tooltip />
            <Pie data={data} dataKey="value" nameKey="key" innerRadius={55} outerRadius={90}>
              {data.map((d) => (
                <Cell key={d.key} fill={COLOR_MAP[d.key] ?? "#8b5cf6"} />
              ))}
            </Pie>
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function BarDist(props: { title: string; data: Record<string, number>; limit?: number }) {
  const data = toKv(props.data, props.limit);
  return (
    <div className="panel">
      <div style={{ fontWeight: 650, marginBottom: 10 }}>{props.title}</div>
      <div style={{ width: "100%", height: 260 }}>
        <ResponsiveContainer>
          <BarChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
            <CartesianGrid stroke="rgba(255,255,255,0.10)" />
            <XAxis dataKey="key" tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <YAxis tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <Tooltip />
            <Bar dataKey="value" fill="rgba(139,92,246,0.8)" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function ManaCurve(props: { data: Record<string, number> }) {
  // Keep bins in order
  const bins = ["0", "1", "2", "3", "4", "5", "6", "7+"];
  const data = bins.map((b) => ({ key: b, value: props.data?.[b] ?? 0 }));
  return (
    <div className="panel">
      <div style={{ fontWeight: 650, marginBottom: 10 }}>Mana curve</div>
      <div style={{ width: "100%", height: 240 }}>
        <ResponsiveContainer>
          <BarChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
            <CartesianGrid stroke="rgba(255,255,255,0.10)" />
            <XAxis dataKey="key" tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <YAxis tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <Tooltip />
            <Bar dataKey="value" fill="rgba(52,211,153,0.75)" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function FormatLegalities(props: { data: Record<string, Record<string, number>> | undefined | null }) {
  const formats = Object.keys(props.data ?? {});
  if (!formats.length) return null;

  // Normalize to a stacked-bar friendly row per format.
  const statuses = new Set<string>();
  for (const fmt of formats) for (const st of Object.keys(props.data?.[fmt] ?? {})) statuses.add(st);
  const statusList = Array.from(statuses).sort();

  const rows = formats.map((fmt) => {
    const base: any = { format: fmt };
    for (const st of statusList) base[st] = props.data?.[fmt]?.[st] ?? 0;
    return base;
  });

  const palette = ["#34d399", "#60a5fa", "#fbbf24", "#fb7185", "#a78bfa", "#94a3b8"];

  return (
    <div className="panel">
      <div style={{ fontWeight: 650, marginBottom: 10 }}>Format legality breakdown</div>
      <div style={{ width: "100%", height: 280 }}>
        <ResponsiveContainer>
          <BarChart data={rows} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
            <CartesianGrid stroke="rgba(255,255,255,0.10)" />
            <XAxis dataKey="format" tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <YAxis tick={{ fill: "rgba(255,255,255,0.70)", fontSize: 12 }} />
            <Tooltip />
            <Legend />
            {statusList.map((st, idx) => (
              <Bar key={st} dataKey={st} stackId="a" fill={palette[idx % palette.length]} radius={[6, 6, 0, 0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="muted" style={{ fontSize: 12 }}>
        Statuses come from Scryfall legalities (e.g. legal / not_legal / banned / restricted).
      </div>
    </div>
  );
}

