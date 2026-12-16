import { useMemo, useState } from "react";
import { ForestPlot } from "../components/charts";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  ErrorBox,
  Loading,
  Note,
  Panel,
  SectionHeader,
  Stat,
  Table,
  Td,
  Th,
  VerdictBadge,
} from "../components/ui";
import { api } from "../lib/api";
import { fmt, fmtP, fmtPct } from "../lib/format";
import { useApi } from "../lib/useApi";

const SCENARIO_LABEL: Record<string, string> = {
  train_demand: "Training demand",
  c1: "4x4c1",
  c2: "4x4c2",
  "train_x0.8": "x0.8 traffic",
  "train_x1.2": "x1.2 traffic",
};
const scenarioName = (key: string) => SCENARIO_LABEL[key] ?? key;

export default function Significance() {
  const { data, error, loading } = useApi(() => api.significance(), "significance");
  const [metric, setMetric] = useState("mean_waiting");
  const [scenario, setScenario] = useState("train_demand");

  const rows = data?.rows ?? [];
  const metrics = useMemo(() => {
    const seen = new Map<string, string>();
    for (const row of rows) if (!seen.has(row.metric)) seen.set(row.metric, row.metric_label);
    return Array.from(seen.entries()).map(([key, label]) => ({ key, label }));
  }, [rows]);

  const scenarios = useMemo(() => {
    const seen: string[] = [];
    for (const row of rows) if (!seen.includes(row.scenario)) seen.push(row.scenario);
    return seen;
  }, [rows]);

  const filtered = useMemo(() => {
    return rows.filter(
      (row) => (scenario === "all" || row.scenario === scenario) && (metric === "all" || row.metric === metric),
    );
  }, [rows, metric, scenario]);

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data) return null;

  // The counters describe what the page is showing, so they follow the demand and metric filters.
  const established = filtered.filter((row) => row.established).length;
  const notEstablished = filtered.length - established;

  const forestRows = filtered
    .filter((row) => row.pct_change !== null && row.ci95_low !== null && row.ci95_high !== null)
    .map((row) => {
      const scale = Math.abs(row.mean_b ?? 1) || 1;
      return {
        key: `${row.scenario}-${row.contrast}-${row.metric}`,
        label: `${row.a_label} vs ${row.b_label}`,
        sublabel: [scenario === "all" ? scenarioName(row.scenario) : "", metric === "all" ? row.metric_label : ""].filter(Boolean).join(" · ") || undefined,
        center: row.pct_change ?? 0,
        low: ((row.ci95_low ?? 0) / scale) * 100,
        high: ((row.ci95_high ?? 0) / scale) * 100,
        established: row.established,
        better: row.better_side === "a",
        valueText: fmtPct(row.pct_change),
        pText: `p = ${fmtP(row.p)}`,
      };
    });

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Significance"
        title="What the data can actually separate"
        subtitle="Paired t-tests over the evaluation seeds, which fix the traffic realisation so runs can be paired. The bar is the 95% interval of the change; if it crosses zero, the difference is not established."
        right={
          <div className="flex gap-2">
            <Badge tone="positive">{established} established</Badge>
            <Badge tone="caution">{notEstablished} not established</Badge>
          </div>
        }
      />

      <Panel>
        <div className="mb-3 flex flex-wrap gap-1.5">
          {["all", ...scenarios].map((sc) => (
            <button
              key={sc}
              onClick={() => setScenario(sc)}
              className={`rounded-md px-2.5 py-1 text-[11.5px] transition-colors ${
                sc === scenario ? "bg-ink-700 text-slate-100" : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
              }`}
            >
              {sc === "all" ? "All demand patterns" : scenarioName(sc)}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            <button
              onClick={() => setMetric("all")}
              className={`rounded-md px-2.5 py-1 text-[11.5px] transition-colors ${
                metric === "all" ? "bg-ink-700 text-slate-100" : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
              }`}
            >
              All metrics
            </button>
            {metrics.map((m) => (
              <button
                key={m.key}
                onClick={() => setMetric(m.key)}
                className={`rounded-md px-2.5 py-1 text-[11.5px] transition-colors ${
                  m.key === metric ? "bg-ink-700 text-slate-100" : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
          <div className="text-[11.5px] text-slate-500">
            {filtered.length} tests, {filtered[0]?.n_pairs ?? 0} pairs each
          </div>
        </div>

        <div className="mt-5">
          <ForestPlot rows={forestRows} />
          <div className="mt-2 flex justify-between pl-[41%] pr-[27%] text-[10.5px] text-slate-600">
            <span>further left: A lower than B</span>
            <span>0 = no difference</span>
            <span>further right: A higher</span>
          </div>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <Stat
            label="Green"
            value={established}
            sub="interval excludes zero at the 0.05 level"
            tone="positive"
          />
          <Stat
            label="Amber"
            value={notEstablished}
            sub="interval includes zero: not established"
            tone="caution"
          />
          <Stat
            label="Pairs per test"
            value={filtered[0]?.n_pairs ?? 0}
            sub="more evaluation seeds, not a different test, is what would tighten this"
          />
        </div>
      </Panel>

      <Panel padded={false}>
        <div className="p-5 sm:p-6">
          <SectionHeader
            title="Every test"
            hint="A is the first controller named in the contrast. The change is A against B, so a negative change means A is lower. Established means p below 0.05."
          />
        </div>
        <div className="overflow-x-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[1080px]">
            <thead>
              <tr>
                <Th>Contrast</Th>
                <Th>Demand</Th>
                <Th>Metric</Th>
                <Th align="right">A</Th>
                <Th align="right">B</Th>
                <Th align="right">Change</Th>
                <Th align="right">t</Th>
                <Th align="right">p</Th>
                <Th align="right">dz</Th>
                <Th align="right">95% interval</Th>
                <Th>Verdict</Th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((row) => (
                <tr key={`${row.scenario}-${row.contrast}-${row.metric}`} className="hover:bg-ink-800/40">
                  <Td>
                    <span className="text-slate-200">{row.a_label}</span>
                    <span className="text-slate-500"> vs </span>
                    <span className="text-slate-400">{row.b_label}</span>
                  </Td>
                  <Td>{scenarioName(row.scenario)}</Td>
                  <Td>{row.metric_label}</Td>
                  <Td align="right">{fmt(row.mean_a, 3)}</Td>
                  <Td align="right">{fmt(row.mean_b, 3)}</Td>
                  <Td align="right" className={row.better_side === "a" ? "text-signal-400" : ""}>
                    {fmtPct(row.pct_change)}
                  </Td>
                  <Td align="right">{fmt(row.t, 2)}</Td>
                  <Td align="right">{fmtP(row.p)}</Td>
                  <Td align="right">{fmt(row.cohen_dz, 2)}</Td>
                  <Td align="right">
                    [{fmt(row.ci95_low, 3)}, {fmt(row.ci95_high, 3)}]
                  </Td>
                  <Td>
                    <VerdictBadge established={row.established} />
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        <Note>
          With {filtered[0]?.n_pairs ?? 0} pairs a test has {Math.max((filtered[0]?.n_pairs ?? 1) - 1, 0)}{" "}
          degrees of freedom, so the interval is wide and only a large, consistent difference clears zero.
          A non-parametric test is not a way out: an exact Wilcoxon signed-rank test on {filtered[0]?.n_pairs ?? 0}{" "}
          pairs cannot return a p-value below 0.25. More evaluation seeds is the fix.
        </Note>
        <Note>
          Every row is a paired comparison on the same demand realisation. For a method with several trained
          models, the models are averaged per evaluation seed first, so the test measures controllers and not
          training-seed luck.
        </Note>
      </div>
    </div>
  );
}
