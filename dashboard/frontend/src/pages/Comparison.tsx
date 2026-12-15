import { useMemo, useState } from "react";
import { MetricBars } from "../components/charts";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  ErrorBox,
  Loading,
  MethodTag,
  methodShort,
  Note,
  Panel,
  SectionHeader,
  Table,
  Td,
  Th,
} from "../components/ui";
import { api } from "../lib/api";
import { fmt, fmtPct } from "../lib/format";
import { useApi } from "../lib/useApi";

export default function Comparison() {
  const [scenario, setScenario] = useState<string | null>(() => {
    if (typeof window === "undefined") return null;
    return new URLSearchParams(window.location.search).get("scenario");
  });
  // One light call for the scenario list, then one call per selected scenario.
  const { data: index } = useApi(() => api.comparison(), "scenario-index");
  const activeScenario = scenario ?? index?.scenarios?.[0]?.key ?? "train_demand";
  const { data, error, loading } = useApi(() => api.comparison(activeScenario), activeScenario);
  const [metricKey, setMetricKey] = useState("mean_waiting");
  const { data: runData } = useApi(() => api.runs(activeScenario), activeScenario);

  const metric = data?.metrics.find((m) => m.key === metricKey) ?? data?.metrics?.[0];

  const bestPerMetric = useMemo(() => {
    const best: Record<string, string | null> = {};
    for (const m of data?.metrics ?? []) {
      const rows = (data?.methods ?? [])
        .map((row) => ({ method: row.method, value: row.metrics[m.key]?.mean ?? null }))
        .filter((r) => r.value !== null) as { method: string; value: number }[];
      if (rows.length === 0) {
        best[m.key] = null;
        continue;
      }
      rows.sort((a, b) => (m.better === "lower" ? a.value - b.value : b.value - a.value));
      best[m.key] = rows[0].method;
    }
    return best;
  }, [data]);

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data || !metric) return null;

  const bestCyclic = data.methods[0]?.improvement.best_cyclic_baseline ?? null;
  const singleRun = data.methods.every((row) => row.n_runs <= 1);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Comparison"
        title="Every controller, on every demand pattern"
        subtitle="Means over the evaluation runs of each method. Error bars are the run-to-run standard deviation; for a method with one run there is none to show."
        right={<Badge tone="neutral">{data.methods.length} methods</Badge>}
      />

      <div className="flex flex-wrap items-center gap-2">
        {data.scenarios.map((item) => (
          <button
            key={item.key}
            onClick={() => setScenario(item.key)}
            className={`rounded-lg border px-3 py-1.5 text-[12.5px] transition-colors ${
              item.key === activeScenario
                ? "border-signal-500/40 bg-signal-500/10 text-signal-400"
                : "border-ink-700 bg-ink-850/60 text-slate-400 hover:text-slate-200"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {data.scenario_note ? (
        <div className="rounded-xl border border-caution/30 bg-caution/5 px-4 py-3 text-[12.5px] leading-relaxed text-caution/90">
          <span className="font-medium uppercase tracking-wide">Before comparing these rows. </span>
          {data.scenario_note}
        </div>
      ) : null}

      <Panel>
        <SectionHeader
          title={`${metric.label} by controller`}
          hint={metric.definition}
          action={
            <div className="flex flex-wrap gap-1.5">
              {data.metrics.map((m) => (
                <button
                  key={m.key}
                  onClick={() => setMetricKey(m.key)}
                  className={`rounded-md px-2.5 py-1 text-[11.5px] transition-colors ${
                    m.key === metric.key
                      ? "bg-ink-700 text-slate-100"
                      : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
                  }`}
                >
                  {m.short}
                </button>
              ))}
            </div>
          }
        />
        <MetricBars
          rows={data.methods.map((row) => ({
            method: row.method,
            label: methodShort(row.method),
            value: row.metrics[metric.key]?.mean ?? null,
            std: row.metrics[metric.key]?.std ?? null,
            highlight: bestPerMetric[metric.key] === row.method,
          }))}
          unit={metric.unit}
          decimals={metric.decimals}
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-[11.5px] text-slate-500">
          <span>
            {metric.better === "lower" ? "Shorter is better" : "Taller is better"}. Best value:{" "}
            <span className="text-slate-300">
              {data.methods.find((m) => m.method === bestPerMetric[metric.key])?.label ?? "n/a"}
            </span>
          </span>
          <span>{metric.caveat}</span>
        </div>
      </Panel>

      <Panel padded={false}>
        <div className="p-5 sm:p-6">
          <SectionHeader
            title="The table behind the chart"
            hint={`Mean and run-to-run spread for every method on ${data.scenario_label ?? activeScenario}. The last two columns are the change against the default program and against the best hand-written cycle.`}
          />
        </div>
        <div className="overflow-x-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[1080px]">
            <thead>
              <tr>
                <Th>Controller</Th>
                <Th align="right">Models</Th>
                <Th align="right">Runs</Th>
                {data.metrics.map((m) => (
                  <Th key={m.key} align="right">
                    {m.short}
                    <span className="ml-1 normal-case text-slate-600">({m.unit})</span>
                  </Th>
                ))}
                <Th align="right">Waiting vs fixed</Th>
                <Th align="right">Waiting vs best cycle</Th>
              </tr>
            </thead>
            <tbody>
              {data.methods.map((row) => (
                <tr key={row.method} className="hover:bg-ink-800/40">
                  <Td>
                    <MethodTag method={row.method} label={row.label} />
                  </Td>
                  <Td align="right">{row.n_models}</Td>
                  <Td align="right">{row.n_runs}</Td>
                  {data.metrics.map((m) => {
                    const cell = row.metrics[m.key];
                    const isBest = bestPerMetric[m.key] === row.method;
                    return (
                      <Td key={m.key} align="right" className={isBest ? "text-signal-400" : ""}>
                        {fmt(cell?.mean ?? null, m.decimals)}
                        {cell?.std !== null && cell?.std !== undefined ? (
                          <span className="text-slate-500"> ± {fmt(cell.std, m.decimals)}</span>
                        ) : (
                          <span className="text-slate-600"> single</span>
                        )}
                      </Td>
                    );
                  })}
                  <Td align="right">{fmtPct(row.improvement.vs_fixed_pct[metricKey] ?? null)}</Td>
                  <Td align="right">
                    {row.improvement.vs_best_cyclic_pct[metricKey] === null
                      ? "n/a"
                      : fmtPct(row.improvement.vs_best_cyclic_pct[metricKey])}
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
        <div className="border-t border-ink-800 px-5 py-4 text-[12px] text-slate-500 sm:px-6">
          Best cyclic plan in this scenario: <span className="text-slate-300">{bestCyclic ?? "not recorded"}</span>.
          {singleRun
            ? " Most rows here have a single run, so no spread is shown and no paired test is possible."
            : " For a method with several trained models the spread also contains the difference between training seeds."}
        </div>
      </Panel>

      <Panel padded={false}>
        <div className="p-5 sm:p-6">
          <SectionHeader
            title="Every individual run"
            hint="One row per model and evaluation seed. This is the raw material behind the means above, so a single odd run is visible instead of hidden in an average."
            action={<Badge tone="neutral">{runData?.count ?? 0} runs</Badge>}
          />
        </div>
        <div className="max-h-[460px] overflow-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[900px]">
            <thead>
              <tr>
                <Th>Controller</Th>
                <Th>Model</Th>
                <Th align="right">Train seed</Th>
                <Th align="right">Eval seed</Th>
                <Th align="right">Waiting (s)</Th>
                <Th align="right">Halting</Th>
                <Th align="right">Speed (m/s)</Th>
                <Th align="right">Throughput</Th>
                <Th align="right">Backlog</Th>
                <Th>Source file</Th>
              </tr>
            </thead>
            <tbody>
              {(runData?.runs ?? []).map((run, index) => (
                <tr key={`${run.method}-${run.variant}-${run.eval_seed}-${index}`} className="hover:bg-ink-800/40">
                  <Td>
                    <MethodTag method={run.method} label={run.label} />
                  </Td>
                  <Td className="font-mono text-[11.5px] text-slate-400">{run.variant}</Td>
                  <Td align="right">{run.train_seed ?? "n/a"}</Td>
                  <Td align="right">{run.eval_seed ?? "n/a"}</Td>
                  <Td align="right">{fmt(run.metrics.mean_waiting, 3)}</Td>
                  <Td align="right">{fmt(run.metrics.mean_queue, 1)}</Td>
                  <Td align="right">{fmt(run.metrics.mean_speed, 2)}</Td>
                  <Td align="right">{fmt(run.metrics.throughput, 0)}</Td>
                  <Td align="right">{fmt(run.metrics.final_backlogged, 0)}</Td>
                  <Td className="font-mono text-[11px] text-slate-500">{run.source_file}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </Panel>

      <Note>
        A comparison that reports only waiting time would rank the short-cycle and Q-learning policies well on
        4x4c2 while they leave thousands of vehicles outside the network. Read waiting next to throughput and
        backlog, which is why both are in every table here.
      </Note>
    </div>
  );
}
