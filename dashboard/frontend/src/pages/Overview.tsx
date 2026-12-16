import { Link } from "react-router-dom";
import { PageHeader } from "../components/Layout";
import { Badge, ErrorBox, KeyValue, Loading, Panel, SectionHeader, Stat, VerdictBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmt, fmtP, fmtPct } from "../lib/format";
import { useApi } from "../lib/useApi";

export default function Overview() {
  const { data, error, loading } = useApi(() => api.overview(), "overview");

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data) return null;

  const { study, evidence, lead, cards, caveats } = data;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Results dashboard"
        title="Two learned controllers against the plans a practitioner would write"
        subtitle={study.question}
        right={
          <div className="flex flex-wrap gap-2">
            <Badge tone="neutral">{evidence.n_pairs} eval seeds</Badge>
            <Badge tone="neutral">{evidence.n_models} trained models</Badge>
            <Badge tone="neutral">{evidence.n_runs} runs compared</Badge>
          </div>
        }
      />

      <Panel className="relative overflow-hidden">
        <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-signal-500/10 blur-3xl" />
        <div className="relative">
          <div className="text-[11px] font-medium uppercase tracking-[0.14em] text-slate-500">
            The headline, as the data supports it
          </div>
          <p className="mt-3 max-w-4xl text-[19px] leading-relaxed text-slate-100">
            {lead.parts.map((part, index) => (
              <span
                key={index}
                className={
                  part.tone === "positive"
                    ? "text-slate-100"
                    : part.tone === "established"
                      ? "text-signal-400"
                      : "text-caution"
                }
              >
                {index > 0 ? (index === lead.parts.length - 1 ? ", and " : ", ") : ""}
                {part.text}
              </span>
            ))}
            <span className="text-slate-400">.</span>
          </p>
          <div className="mt-4 flex flex-wrap gap-2 text-[12px] text-slate-400">
            <span className="rounded-md bg-ink-800 px-2 py-1">
              Best learned controller: <span className="text-slate-200">{data.best_ppo_label}</span>
            </span>
            <span className="rounded-md bg-ink-800 px-2 py-1">
              Best hand-written plan: <span className="text-slate-200">{data.best_cyclic_label}</span>
            </span>
            <span className="rounded-md bg-ink-800 px-2 py-1">
              Evaluation seeds: <span className="text-slate-200">{evidence.eval_seeds.join(", ")}</span>
            </span>
          </div>
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        {cards.map((card) => (
          <Panel key={card.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-[15px] font-semibold text-slate-100">{card.title}</h2>
                <p className="mt-1 text-[12px] text-slate-500">{card.detail}</p>
              </div>
              <VerdictBadge verdict={card.verdict} />
            </div>

            <div className="mt-4 space-y-2.5">
              {card.stats.map((stat) => {
                const better = stat.better_side === "a";
                return (
                  <div key={stat.metric} className="grid grid-cols-[1.1fr_1fr_auto_auto] items-center gap-3 text-[12.5px]">
                    <div className="text-slate-400">{stat.short}</div>
                    <div className="tnum text-slate-200">
                      {fmt(stat.mean_a, stat.decimals)}
                      {stat.mean_b !== null ? (
                        <span className="text-slate-500"> vs {fmt(stat.mean_b, stat.decimals)}</span>
                      ) : null}
                      <span className="ml-1 text-[11px] text-slate-600">{stat.unit}</span>
                    </div>
                    <div
                      className={`tnum w-16 text-right ${
                        stat.pct_change === null
                          ? "text-slate-500"
                          : better
                            ? "text-signal-400"
                            : "text-caution"
                      }`}
                    >
                      {stat.pct_change === null ? "n/a" : fmtPct(stat.pct_change)}
                    </div>
                    <div className="w-24 text-right">
                      {stat.p === null || stat.p === undefined ? (
                        <span className="text-[11px] text-slate-600">reference</span>
                      ) : (
                        <span
                          className={`tnum rounded px-1.5 py-0.5 text-[11px] ${
                            stat.established ? "bg-signal-500/10 text-signal-400" : "bg-caution/10 text-caution"
                          }`}
                        >
                          p = {fmtP(stat.p)}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </Panel>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.25fr_1fr]">
        <Panel>
          <SectionHeader
            title="What is being compared"
            hint="One environment, one demand file, one reward. The only thing that changes is the controller."
          />
          <KeyValue
            items={[
              { k: "Network", v: study.network },
              { k: "Demand", v: study.demand },
              { k: "Episode", v: study.episode },
              { k: "Observation", v: study.observation },
              { k: "Action", v: study.action },
              { k: "Reward", v: study.reward },
              { k: "Learned controllers", v: study.techniques },
              { k: "Baselines", v: study.baselines },
            ]}
          />
        </Panel>

        <Panel>
          <SectionHeader
            title="How to read these numbers"
            hint={`${caveats.length} limits that shape every claim on this site.`}
          />
          <ul className="space-y-3">
            {caveats.map((caveat) => (
              <li key={caveat.id} className="flex gap-3">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-caution/70" />
                <div>
                  <div className="text-[13px] font-medium text-slate-200">{caveat.title}</div>
                  <p className="mt-0.5 text-[12.5px] leading-relaxed text-slate-400">{caveat.body}</p>
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          {
            to: "/comparison",
            title: "Comparison",
            body: "Every method on every demand pattern, with run-to-run spread and the change against fixed-time and against the best cycle.",
          },
          {
            to: "/significance",
            title: "Significance",
            body: "Paired tests over the evaluation seeds, with the interval drawn. What the data can and cannot separate.",
          },
          {
            to: "/explainability",
            title: "Explainability",
            body: "SHAP on the PPO policy and surrogate trees on the Q-table, with the faithfulness and stability tests.",
          },
        ].map((item) => (
          <Link key={item.to} to={item.to} className="group">
            <Panel className="h-full transition-colors group-hover:border-signal-500/40">
              <div className="flex items-center justify-between">
                <h3 className="text-[14px] font-semibold text-slate-100">{item.title}</h3>
                <span className="text-slate-600 transition-transform group-hover:translate-x-0.5 group-hover:text-signal-400">
                  →
                </span>
              </div>
              <p className="mt-2 text-[12.5px] leading-relaxed text-slate-400">{item.body}</p>
            </Panel>
          </Link>
        ))}
      </div>

      <Panel>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex gap-8">
            <Stat label="Evaluation seeds" value={evidence.n_pairs} sub="paired across controllers" />
            <Stat label="Trained models" value={evidence.n_models} sub="3 Q-tables and 7 PPO runs in the report" />
            <Stat label="Runs compared" value={evidence.n_runs} sub="model x evaluation seed" />
          </div>
          <p className="max-w-sm text-[12px] leading-relaxed text-slate-500">
            Counts are read from the comparison files each time this page loads. If an experiment is rerun
            and the tables rebuilt, these numbers move with it.
          </p>
        </div>
      </Panel>
    </div>
  );
}
