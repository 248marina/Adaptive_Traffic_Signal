import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ErrorBar,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fmt, fmtPct, fmtSmart } from "../lib/format";
import { methodColor } from "./ui";

const AXIS = { stroke: "#2a3b5a", tick: { fill: "#8b9bb4", fontSize: 11 } };

const TOOLTIP_STYLE = {
  backgroundColor: "#0b1220",
  border: "1px solid #2a3b5a",
  borderRadius: 10,
  fontSize: 12,
  color: "#e6edf7",
};

/** Horizontal bars with the run-to-run standard deviation as an error bar. */
export function MetricBars({
  rows,
  unit,
  decimals,
  height,
}: {
  rows: { method: string; label: string; value: number | null; std: number | null; highlight?: boolean }[];
  unit: string;
  decimals: number;
  height?: number;
}) {
  const data = rows.map((r) => ({
    method: r.method,
    label: r.label,
    value: r.value ?? 0,
    std: r.std ?? 0,
    highlight: r.highlight ?? false,
  }));
  const chartHeight = height ?? Math.max(220, data.length * 38 + 40);

  return (
    <ResponsiveContainer width="100%" height={chartHeight}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 56, bottom: 8, left: 8 }}>
        <CartesianGrid horizontal={false} stroke="#16223a" />
        <XAxis
          type="number"
          stroke={AXIS.stroke}
          tick={AXIS.tick}
          tickFormatter={(v: number) => fmt(v, v >= 100 ? 0 : 2)}
          label={{
            value: unit,
            position: "insideBottomRight",
            offset: -4,
            fill: "#5c6b85",
            fontSize: 11,
          }}
        />
        <YAxis
          type="category"
          dataKey="label"
          width={190}
          stroke={AXIS.stroke}
          tick={{ fill: "#c7d3e6", fontSize: 11.5 }}
        />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          cursor={{ fill: "rgba(148,163,184,0.06)" }}
          formatter={(value: number, _name: string, item: { payload?: { std?: number } }) => [
            `${fmt(value, decimals)} ${unit}${item?.payload?.std ? ` (sd ${fmt(item.payload.std, decimals)})` : ""}`,
            "mean",
          ]}
        />
        <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
          {data.map((entry) => (
            <Cell
              key={entry.method}
              fill={methodColor(entry.method)}
              fillOpacity={entry.highlight ? 1 : 0.82}
            />
          ))}
          <ErrorBar dataKey="std" width={4} strokeWidth={1.2} stroke="#c7d3e6" direction="x" />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Learning curves: mean episode reward against agent steps, one line per run. */
export function PpoCurves({
  series,
  height = 320,
}: {
  series: { run: string; label?: string; points: { timesteps: number; ep_rew_mean: number }[] }[];
  height?: number;
}) {
  const merged = new Map<number, Record<string, number>>();
  for (const line of series) {
    for (const point of line.points) {
      const bucket = Math.round(point.timesteps / 1024) * 1024;
      const row = merged.get(bucket) ?? { timesteps: bucket };
      row[line.run] = point.ep_rew_mean;
      merged.set(bucket, row);
    }
  }
  const data = Array.from(merged.values()).sort((a, b) => a.timesteps - b.timesteps);
  const palette = ["#34d399", "#38bdf8", "#a78bfa", "#fbbf24", "#f472b6", "#2dd4bf", "#fb923c"];

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#16223a" vertical={false} />
        <XAxis
          dataKey="timesteps"
          type="number"
          domain={["dataMin", "dataMax"]}
          stroke={AXIS.stroke}
          tick={AXIS.tick}
          minTickGap={48}
          tickFormatter={(v: number) => `${Math.round(v / 1000)}k`}
        />
        <YAxis stroke={AXIS.stroke} tick={AXIS.tick} width={64} tickFormatter={(v: number) => v.toFixed(2)} />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          formatter={(value: number) => [value?.toFixed(3), "mean episode reward"]}
          labelFormatter={(v: number) => `${Math.round(v).toLocaleString()} agent steps`}
        />
        <Legend verticalAlign="top" align="right" iconType="plainline" wrapperStyle={{ fontSize: 11.5, paddingBottom: 10 }} />
        {series.map((line, index) => (
          <Line
            key={line.run}
            type="monotone"
            dataKey={line.run}
            name={line.label ?? line.run}
            stroke={palette[index % palette.length]}
            strokeWidth={1.8}
            dot={false}
            connectNulls
            isAnimationActive={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Q-learning: mean waiting time per training episode, with epsilon as a second line. */
export function QCurve({
  points,
  height = 300,
}: {
  points: { episode: number | null; mean_waiting_time: number | null; epsilon: number | null }[];
  height?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={points} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#16223a" vertical={false} />
        <XAxis dataKey="episode" stroke={AXIS.stroke} tick={AXIS.tick} />
        <YAxis yAxisId="left" stroke={AXIS.stroke} tick={AXIS.tick} width={56} />
        <YAxis yAxisId="right" orientation="right" stroke={AXIS.stroke} tick={AXIS.tick} width={44} domain={[0, 1]} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Line
          yAxisId="left"
          type="monotone"
          dataKey="mean_waiting_time"
          name="mean waiting (s)"
          stroke="#fb923c"
          strokeWidth={2}
          dot={{ r: 2 }}
          isAnimationActive={false}
        />
        <Line
          yAxisId="right"
          type="monotone"
          dataKey="epsilon"
          name="epsilon (exploration)"
          stroke="#64748b"
          strokeDasharray="4 4"
          strokeWidth={1.5}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

type Interval = {
  key: string;
  label: string;
  sublabel?: string;
  center: number;
  low: number;
  high: number;
  established: boolean;
  better: boolean;
  valueText: string;
  pText: string;
};

/**
 * A forest plot: one row per contrast, a dot at the estimated change and a line
 * for the 95% interval. The zero line is where "no difference" sits.
 */
export function ForestPlot({ rows }: { rows: Interval[] }) {
  if (rows.length === 0) {
    return <div className="text-sm text-slate-500">No rows for this filter.</div>;
  }
  const values = rows.flatMap((r) => [r.low, r.high, 0]);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = (max - min) * 0.12 || 1;
  const lo = min - pad;
  const hi = max + pad;
  const pos = (value: number) => ((value - lo) / (hi - lo)) * 100;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-3 pb-1 text-[11px] uppercase tracking-wide text-slate-500">
        <div className="w-[38%] shrink-0">Contrast</div>
        <div className="flex-1 text-center">change vs B, with 95% interval</div>
        <div className="w-[26%] shrink-0 text-right">numbers</div>
      </div>
      {rows.map((row) => (
        <div key={row.key} className="flex items-center gap-3 rounded-lg px-1 py-1.5 hover:bg-ink-800/50">
          <div className="w-[38%] shrink-0">
            <div className="truncate text-[12.5px] text-slate-200">{row.label}</div>
            {row.sublabel ? <div className="text-[11px] text-slate-500">{row.sublabel}</div> : null}
          </div>
          <div className="relative h-5 flex-1">
            <div className="absolute inset-y-0 left-0 right-0 rounded bg-ink-800/25" />
            <div className="absolute inset-y-0 w-px bg-slate-500/60" style={{ left: `${pos(0)}%` }} />
            <div
              className={`absolute top-1/2 h-[3px] -translate-y-1/2 rounded ${
                row.established ? "bg-signal-400/80" : "bg-caution/70"
              }`}
              style={{ left: `${Math.min(pos(row.low), pos(row.high))}%`, width: `${Math.abs(pos(row.high) - pos(row.low))}%` }}
            />
            <div
              className={`absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-ink-900 ${
                row.established ? "bg-signal-400" : "bg-caution"
              }`}
              style={{ left: `${pos(row.center)}%` }}
            />
          </div>
          <div className="w-[26%] shrink-0 text-right">
            <div className={`tnum text-[12.5px] ${row.better ? "text-signal-400" : "text-slate-300"}`}>{row.valueText}</div>
            <div className="tnum text-[11px] text-slate-500">{row.pText}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

/** Box-and-whisker over a distribution, used for the SHAP value spreads. */
export function DistributionPlot({
  rows,
  unit = "SHAP value (probability units)",
}: {
  rows: { label: string; values: number[]; group?: string }[];
  unit?: string;
}) {
  const quantile = (sorted: number[], q: number) => {
    if (sorted.length === 0) return 0;
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sorted[base + 1] !== undefined
      ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
      : sorted[base];
  };
  const stats = rows.map((row) => {
    const sorted = [...row.values].sort((a, b) => a - b);
    return {
      label: row.label,
      group: row.group,
      p05: quantile(sorted, 0.05),
      p25: quantile(sorted, 0.25),
      p50: quantile(sorted, 0.5),
      p75: quantile(sorted, 0.75),
      p95: quantile(sorted, 0.95),
    };
  });
  const values = stats.flatMap((s) => [s.p05, s.p95, 0]);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = (max - min) * 0.08 || 0.01;
  const lo = min - pad;
  const hi = max + pad;
  const pos = (value: number) => ((value - lo) / (hi - lo)) * 100;

  return (
    <div className="space-y-1">
      <div className="flex items-center gap-3 pb-1 text-[11px] uppercase tracking-wide text-slate-500">
        <div className="w-[36%] shrink-0">Feature</div>
        <div className="flex-1 text-center">{unit}</div>
        <div className="w-[16%] shrink-0 text-right">median</div>
      </div>
      {stats.map((s) => (
        <div key={s.label} className="flex items-center gap-3 py-1">
          <div className="w-[36%] shrink-0 truncate text-[12px] text-slate-300">{s.label}</div>
          <div className="relative h-4 flex-1">
            <div className="absolute inset-y-0 left-0 right-0 rounded bg-ink-800/50" />
            <div className="absolute inset-y-0 w-px bg-ink-600" style={{ left: `${pos(0)}%` }} />
            <div
              className="absolute top-1/2 h-px -translate-y-1/2 bg-slate-500"
              style={{ left: `${pos(s.p05)}%`, width: `${Math.max(pos(s.p95) - pos(s.p05), 0.4)}%` }}
            />
            <div
              className="absolute top-1/2 h-3 -translate-y-1/2 rounded-sm bg-signal-500/40"
              style={{ left: `${pos(s.p25)}%`, width: `${Math.max(pos(s.p75) - pos(s.p25), 0.6)}%` }}
            />
            <div
              className="absolute top-1/2 h-3 w-[2px] -translate-y-1/2 bg-signal-400"
              style={{ left: `${pos(s.p50)}%` }}
            />
          </div>
          <div className="tnum w-[16%] shrink-0 text-right text-[12px] text-slate-300">
            {fmtSmart(s.p50)}
          </div>
        </div>
      ))}
    </div>
  );
}

/** A simple labelled bar list for importance rankings. */
export function BarList({
  rows,
  max,
  formatValue = (v: number) => fmtSmart(v),
  color = "#10b981",
}: {
  rows: { label: string; value: number | null; group?: string }[];
  max?: number;
  formatValue?: (value: number) => string;
  color?: string;
}) {
  const peak = max ?? Math.max(...rows.map((r) => r.value ?? 0), 0.0001);
  const groupColor: Record<string, string> = {
    density: color,
    queue: "#38bdf8",
    phase: "#a78bfa",
    min_green: "#64748b",
    flag: "#f59e0b",
    ppo: "#34d399",
    q: "#fb923c",
  };
  return (
    <div className="space-y-1.5">
      {rows.map((row) => {
        const value = row.value ?? 0;
        const width = Math.max((value / peak) * 100, 0.5);
        return (
          <div key={row.label} className="flex items-center gap-3">
            <div className="w-[42%] shrink-0 truncate text-[12px] text-slate-300">{row.label}</div>
            <div className="relative h-3.5 flex-1 rounded bg-ink-800/70">
              <div
                className="absolute inset-y-0 left-0 rounded"
                style={{
                  width: `${width}%`,
                  backgroundColor: row.group ? groupColor[row.group] ?? color : color,
                  opacity: 0.85,
                }}
              />
            </div>
            <div className="tnum w-16 shrink-0 text-right text-[12px] text-slate-300">
              {formatValue(value)}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function DeltaText({ value }: { value: number | null }) {
  if (value === null) return <span className="text-slate-500">n/a</span>;
  const tone = value < 0 ? "text-signal-400" : value > 0 ? "text-caution" : "text-slate-400";
  return <span className={tone}>{fmtPct(value)}</span>;
}
