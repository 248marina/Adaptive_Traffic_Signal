import { useState } from "react";
import { BarList, PpoCurves, QCurve } from "../components/charts";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  ErrorBox,
  Loading,
  Note,
  Panel,
  SectionHeader,
  Table,
  Td,
  Th,
} from "../components/ui";
import { api } from "../lib/api";
import { fmt, fmtInt } from "../lib/format";
import { useApi } from "../lib/useApi";

export default function Learning() {
  const { data, error, loading } = useApi(() => api.learning(), "learning");
  const { data: cost } = useApi(() => api.cost(), "cost");
  const [selected, setSelected] = useState<string[] | null>(null);

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data) return null;

  const curves = data.ppo_curves.filter((curve) => curve.points.length > 0);
  const shown = selected ?? curves.map((curve) => curve.run);
  const visibleCurves = curves.filter((curve) => shown.includes(curve.run));

  const convergenceRows = data.convergence.map((row) => ({
    label: row.run,
    value: row.agent_steps_to_90pct,
    group: row.run.startsWith("ppo") ? "ppo" : "q",
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Learning and cost"
        title="How fast the policies learned, and what that cost"
        subtitle="Rewards from the two techniques are not on the same scale, so the convergence table compares how much of each run's own improvement was reached after how many agent-steps."
        right={<Badge tone="neutral">{curves.length} PPO runs</Badge>}
      />

      <div className="grid gap-4 lg:grid-cols-[1fr_1.1fr]">
        <Panel>
          <SectionHeader
            title="Steps to 90% of the improvement"
            hint="Agent-steps: one decision of one traffic light. One 3600 s episode is 720 x 16 = 11,520 agent-steps."
          />
          <BarList
            rows={convergenceRows}
            formatValue={(value) => `${Math.round(value / 1000)}k`}
            color="#34d399"
          />
          <div className="mt-4 text-[11.5px] leading-relaxed text-slate-500">
            Bars are agent-steps to 90% of each run's own improvement. Totals:{" "}
            {data.convergence
              .map((row) => `${row.run} ${fmtInt(row.total_agent_steps)}`)
              .join(", ")}{" "}
            steps.
          </div>
        </Panel>

        <Panel>
          <SectionHeader
            title="PPO learning curves"
            hint="Mean episode reward per rollout chunk, straight from the training logs. The multi-demand runs change demand file between chunks, which is why their curves step."
            action={
              <div className="flex flex-wrap gap-1.5">
                {curves.map((curve) => (
                  <button
                    key={curve.run}
                    onClick={() =>
                      setSelected(
                        shown.includes(curve.run)
                          ? shown.filter((run) => run !== curve.run)
                          : [...shown, curve.run],
                      )
                    }
                    className={`rounded-md px-2 py-0.5 text-[11px] transition-colors ${
                      shown.includes(curve.run)
                        ? "bg-ink-700 text-slate-100"
                        : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
                    }`}
                  >
                    {curve.run}
                  </button>
                ))}
              </div>
            }
          />
          <PpoCurves
            series={visibleCurves.map((curve) => ({
              ...curve,
              label: curve.run.replace("300000_", "300k ").replace("600000_", "600k ").replace("_", " "),
            }))}
            height={300}
          />
        </Panel>
      </div>

      <Panel>
        <SectionHeader
          title="Q-learning training, episode by episode"
          hint="Mean waiting time per training episode against the exploration rate. The early episodes are mostly random moves, so the curve falls as epsilon decays."
        />
        <QCurve points={data.q_learning} height={300} />
        <div className="mt-3 grid gap-2 text-[12px] text-slate-500 sm:grid-cols-3">
          <div>
            Episodes logged: <span className="text-slate-300">{data.q_learning.length}</span>
          </div>
          <div>
            Epsilon:{" "}
            <span className="text-slate-300">
              {fmt(data.q_learning[0]?.epsilon, 3)} to {fmt(data.q_learning.at(-1)?.epsilon, 3)}
            </span>
          </div>
          <div>
            Mean waiting:{" "}
            <span className="text-slate-300">
              {fmt(data.q_learning[0]?.mean_waiting_time, 2)} s to{" "}
              {fmt(data.q_learning.at(-1)?.mean_waiting_time, 2)} s
            </span>
          </div>
        </div>
      </Panel>

      <Panel padded={false}>
        <div className="p-5 sm:p-6">
          <SectionHeader
            title="Compute cost"
            hint="Training wall time and evaluation time per episode, as recorded by the runs themselves. Q-learning's wall time was never logged."
          />
        </div>
        <div className="overflow-x-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[760px]">
            <thead>
              <tr>
                <Th>Technique</Th>
                <Th>Model</Th>
                <Th align="right">Training agent-steps</Th>
                <Th align="right">Training time (s)</Th>
                <Th align="right">Evaluation per episode (s)</Th>
              </tr>
            </thead>
            <tbody>
              {(cost?.rows ?? []).map((row) => (
                <tr key={`${row.technique}-${row.model}`} className="hover:bg-ink-800/40">
                  <Td>{row.technique}</Td>
                  <Td className="font-mono text-[11.5px] text-slate-400">{row.model}</Td>
                  <Td align="right">{fmtInt(row.training_agent_steps)}</Td>
                  <Td align="right">
                    {row.training_time_s !== null ? fmtInt(row.training_time_s) : row.training_time_raw || "n/a"}
                  </Td>
                  <Td align="right">
                    {row.eval_time_per_episode_s !== null
                      ? fmt(row.eval_time_per_episode_s, 1)
                      : row.eval_time_raw || "n/a"}
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
        <div className="border-t border-ink-800 px-5 py-4 text-[12px] text-slate-500 sm:px-6">
          PPO times are wall-clock times on the author's machine; the same step count took 1.6x longer for one
          seed than another, so differences of that size are machine load, not algorithm.
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        <Note>
          Both techniques reach 90% of their own improvement after roughly 150k to 270k agent-steps, so sample
          efficiency is similar. Where they differ is the ceiling: the evaluation shows PPO ending with a lower
          queue, not learning faster.
        </Note>
        <Note>
          The Q-learning curve still contains epsilon-greedy exploration and comes from a single training run,
          so its dip cannot be separated from training noise. The multi-demand PPO runs are left out of the
          convergence table because their demand changes between chunks.
        </Note>
      </div>
    </div>
  );
}
