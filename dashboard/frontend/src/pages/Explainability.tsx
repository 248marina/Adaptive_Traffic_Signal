import { useMemo, useState } from "react";
import { BarList, DistributionPlot } from "../components/charts";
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
} from "../components/ui";
import { api } from "../lib/api";
import { fmt, fmtInt } from "../lib/format";
import { useApi } from "../lib/useApi";

const GROUP_COLORS: Record<string, string> = {
  density: "#10b981",
  queue: "#38bdf8",
  phase: "#a78bfa",
};

export default function Explainability() {
  const { data, error, loading } = useApi(() => api.xai(), "xai");
  const [modelTag, setModelTag] = useState<string | null>(null);
  const [target, setTarget] = useState<"phase1" | "switch">("phase1");

  const models = data?.models ?? [];
  const active = useMemo(
    () => models.find((m) => m.tag === modelTag) ?? models[0],
    [models, modelTag],
  );

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data || !active) return null;

  const importance = active.importance[target] ?? [];
  const distribution = target === "phase1" ? active.shap_phase1 : active.shap_switch;
  const tests = active.tests?.[target];
  const ql = data.q_learning;

  const distributionRows =
    distribution?.features.map((feature) => ({
      label: feature.label,
      group: feature.group,
      values: distribution.values[feature.feature] ?? [],
    })) ?? [];

  const shares = data.compare_models.filter((row) => row.target === target);
  const maxShare = 1;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Explainability"
        title="What the learned policies actually look at"
        subtitle="SHAP values on the PPO policy over 400 explained decisions per model, plus surrogate trees on the Q-table. The tests below are what separates an explanation from a plausible story."
        right={<Badge tone="neutral">{models.length} PPO models explained</Badge>}
      />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {models.map((model) => (
            <button
              key={model.tag}
              onClick={() => setModelTag(model.tag)}
              className={`rounded-lg border px-3 py-1.5 text-[12.5px] transition-colors ${
                model.tag === active.tag
                  ? "border-signal-500/40 bg-signal-500/10 text-signal-400"
                  : "border-ink-700 bg-ink-850/60 text-slate-400 hover:text-slate-200"
              }`}
            >
              {model.label}
            </button>
          ))}
        </div>
        <div className="flex rounded-lg border border-ink-700 bg-ink-850/60 p-0.5">
          {data.targets.map((item) => (
            <button
              key={item.key}
              onClick={() => setTarget(item.key as "phase1" | "switch")}
              className={`rounded-md px-3 py-1 text-[11.5px] transition-colors ${
                target === item.key ? "bg-ink-700 text-slate-100" : "text-slate-500 hover:text-slate-300"
              }`}
            >
              {item.key === "phase1" ? "P(phase 1)" : "P(switch)"}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel>
          <SectionHeader
            title="Feature importance"
            hint={`Mean absolute SHAP value for ${data.targets.find((t) => t.key === target)?.label}, in probability units.`}
          />
          <BarList
            rows={importance.map((row) => ({
              label: row.label,
              value: row.mean_abs_shap,
              group: row.group,
            }))}
          />
          <div className="mt-4 flex flex-wrap gap-3 text-[11px] text-slate-500">
            {Object.entries(GROUP_COLORS).map(([group, color]) => (
              <span key={group} className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-sm" style={{ backgroundColor: color }} />
                {group === "phase" ? "current phase" : group}
              </span>
            ))}
          </div>
        </Panel>

        <Panel>
          <SectionHeader
            title="Spread of the SHAP values"
            hint={`Each row is one feature across ${distribution?.n ?? 0} explained decisions: the bar is the 25th to 75th percentile, the line the 5th to 95th, the mark the median.`}
          />
          <DistributionPlot rows={distributionRows} />
        </Panel>
      </div>

      <Panel>
        <SectionHeader
          title="What carries the decision, across all four models"
          hint="Share of the total absolute SHAP value by feature group. Density dominating is the finding; the queue features mattering little is the honest surprise."
        />
        <div className="space-y-3">
          {shares.map((row) => {
            const total = (row.share_density ?? 0) + (row.share_queue ?? 0) + (row.share_phase ?? 0);
            return (
              <div key={row.model} className="flex items-center gap-3">
                <div className="w-[34%] shrink-0 truncate text-[12.5px] text-slate-300">{row.label}</div>
                <div className="flex h-4 flex-1 overflow-hidden rounded bg-ink-800">
                  <div
                    className="h-full"
                    style={{
                      width: `${((row.share_density ?? 0) / maxShare) * 100}%`,
                      backgroundColor: GROUP_COLORS.density,
                    }}
                    title={`density ${fmt((row.share_density ?? 0) * 100, 1)}%`}
                  />
                  <div
                    className="h-full"
                    style={{
                      width: `${((row.share_queue ?? 0) / maxShare) * 100}%`,
                      backgroundColor: GROUP_COLORS.queue,
                    }}
                    title={`queue ${fmt((row.share_queue ?? 0) * 100, 1)}%`}
                  />
                  <div
                    className="h-full"
                    style={{
                      width: `${((row.share_phase ?? 0) / maxShare) * 100}%`,
                      backgroundColor: GROUP_COLORS.phase,
                    }}
                    title={`phase ${fmt((row.share_phase ?? 0) * 100, 1)}%`}
                  />
                </div>
                <div className="tnum w-40 shrink-0 text-right text-[11.5px] text-slate-400">
                  density {fmt((row.share_density ?? 0) * 100, 0)}%, queue{" "}
                  {fmt((row.share_queue ?? 0) * 100, 0)}%
                  {Math.abs(total - 1) > 0.02 ? (
                    <span className="text-slate-600"> (other {fmt((1 - total) * 100, 0)}%)</span>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
        <Panel>
          <SectionHeader
            title="Tests on this explanation"
            hint={`Faithfulness, stability and rule agreement for ${active.label}.`}
          />
          <div className="grid grid-cols-2 gap-4">
            <Stat
              label="Faithfulness"
              value={tests?.top_over_low ? `${fmt(tests.top_over_low, 0)}x` : "n/a"}
              sub="shuffling the top 3 features changes the output this much more than the bottom 3"
            />
            <Stat
              label="Ranking stability"
              value={tests ? fmt(tests.spearman_seed, 2) : "n/a"}
              sub="Spearman against a held-out seed (1.00 is identical)"
            />
            <Stat
              label="Additivity gap"
              value={tests ? tests.additivity_gap.toExponential(1) : "n/a"}
              sub="sum of SHAP values against the prediction"
            />
            <Stat
              label="Rule agreement"
              value={active.tests?.rule_agreement ? `${fmt(active.tests.rule_agreement * 100, 1)}%` : "n/a"}
              sub="agreement with 'give green to the busier pair of lanes'"
            />
          </div>
          <div className="mt-4 space-y-1.5 text-[12px] text-slate-500">
            <div>
              Real decisions (min-green passed):{" "}
              <span className="text-slate-300">{fmtInt(active.tests?.n_real ?? null)}</span>
            </div>
            <div>
              Switch rate:{" "}
              <span className="text-slate-300">
                {active.tests?.switch_rate ? `${fmt(active.tests.switch_rate * 100, 1)}%` : "n/a"}
              </span>{" "}
              of decisions ask for the other green phase
            </div>
            <div>
              Agreement when the density gap is large:{" "}
              <span className="text-slate-300">
                {active.tests?.rule_agreement_big_gap
                  ? `${fmt(active.tests.rule_agreement_big_gap * 100, 1)}%`
                  : "n/a"}
              </span>
            </div>
          </div>
        </Panel>

        <Panel>
          <SectionHeader
            title="Across models"
            hint="The same three numbers for every explained model, so a single unrepresentative model is visible."
          />
          <Table className="min-w-[420px]">
            <thead>
              <tr>
                <Th>Model</Th>
                <Th align="right">Rule agreement</Th>
                <Th align="right">Switch rate</Th>
                <Th align="right">Faithfulness</Th>
              </tr>
            </thead>
            <tbody>
              {data.compare_models
                .filter((row) => row.target === "phase1")
                .map((row) => (
                  <tr key={row.model}>
                    <Td>{row.label}</Td>
                    <Td align="right">{row.rule_agreement ? `${fmt(row.rule_agreement * 100, 1)}%` : "n/a"}</Td>
                    <Td align="right">{row.switch_rate ? `${fmt(row.switch_rate * 100, 1)}%` : "n/a"}</Td>
                    <Td align="right">{row.faith_ratio ? `${fmt(row.faith_ratio, 0)}x` : "n/a"}</Td>
                  </tr>
                ))}
            </tbody>
          </Table>
          <p className="mt-3 text-[12px] leading-relaxed text-slate-500">
            The single-demand models ask to switch in about 95% of real decisions, which makes them behave like
            a short cyclic plan. That is the same thing the evaluation shows: a 10 s cycle is close to PPO on
            waiting time.
          </p>
        </Panel>
      </div>

      <Panel>
        <SectionHeader
          title="The Q-table, explained by surrogate trees"
          hint={`Held-out fidelity of a depth-limited tree per junction: mean ${fmt(ql.mean_fidelity, 3)} against a majority baseline of ${fmt(ql.majority_baseline, 3)}.`}
          action={
            <Badge tone="caution">
              {ql.agents.filter((agent) => agent.low_fidelity).length} junctions flagged
            </Badge>
          }
        />
        <div className="grid gap-5 lg:grid-cols-[1.2fr_1fr]">
          <div>
            <BarList
              rows={ql.agents.map((agent) => ({
                label: `Junction ${agent.agent}${agent.low_fidelity ? " (low fidelity)" : ""}`,
                value: agent.fidelity,
                group: agent.low_fidelity ? "flag" : "density",
              }))}
              max={1}
              formatValue={(value) => fmt(value, 2)}
            />
          </div>
          <div className="space-y-3">
            <div className="text-[12px] uppercase tracking-wide text-slate-500">Limits, in the author's words</div>
            <ul className="space-y-2">
              {ql.caveats.map((caveat, index) => (
                <li key={index} className="flex gap-2 text-[12.5px] leading-relaxed text-slate-400">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-caution/70" />
                  {caveat}
                </li>
              ))}
            </ul>
            {ql.examples.length > 0 ? (
              <div className="mt-4">
                <div className="text-[12px] uppercase tracking-wide text-slate-500">
                  Example decisions, junction {ql.focus_agent}
                </div>
                <div className="mt-2 space-y-1.5">
                  {ql.examples.slice(0, 4).map((example) => (
                    <div
                      key={example.sim_time}
                      className="rounded-lg border border-ink-700/60 bg-ink-900/50 px-3 py-2 text-[11.5px]"
                    >
                      <div className="flex items-center justify-between text-slate-300">
                        <span>
                          t = {fmt(example.sim_time, 0)} s, phase {example.from_phase} to {example.to_phase}
                        </span>
                        <span className={example.agrees ? "text-signal-400" : "text-caution"}>
                          {example.agrees ? "surrogate agrees" : "surrogate differs"}
                        </span>
                      </div>
                      <div className="mt-1 font-mono text-[11px] leading-relaxed text-slate-500">
                        {example.rule}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </Panel>

      <Note>
        SHAP explains the model, it does not show the model is right. The features are per-junction and the
        policy is shared across all 16 junctions; density and queue are correlated, which is why
        <span className="text-slate-300"> queue_ph1_laneA</span> can carry a counter-intuitive sign.
      </Note>
    </div>
  );
}
