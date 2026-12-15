import type { ReactNode } from "react";

export const METHOD_COLORS: Record<string, string> = {
  "fixed-time": "#64748b",
  random: "#a16207",
  "cyclic-30s": "#7dd3fc",
  "cyclic-15s": "#38bdf8",
  "cyclic-10s": "#0ea5e9",
  "cyclic-5s": "#0369a1",
  "q-learning": "#fb923c",
  "ppo600k-multi": "#6ee7b7",
  "ppo600k-single": "#34d399",
  "ppo300k-single": "#10b981",
};

const SHORT_LABELS: Record<string, string> = {
  "fixed-time": "Fixed-time",
  random: "Random",
  "cyclic-30s": "Cyclic 30 s",
  "cyclic-15s": "Cyclic 15 s",
  "cyclic-10s": "Cyclic 10 s",
  "cyclic-5s": "Cyclic 5 s",
  "q-learning": "Q-learning",
  "ppo600k-multi": "PPO 600k multi",
  "ppo600k-single": "PPO 600k single",
  "ppo300k-single": "PPO 300k single",
};

/** A chart-axis sized version of a method label. */
export function methodShort(method: string): string {
  return SHORT_LABELS[method] ?? method;
}

export function methodColor(method: string): string {
  if (METHOD_COLORS[method]) return METHOD_COLORS[method];
  if (method.startsWith("ppo")) return "#10b981";
  if (method === "q-learning") return "#fb923c";
  return "#64748b";
}

export function Panel({
  children,
  className = "",
  padded = true,
}: {
  children: ReactNode;
  className?: string;
  padded?: boolean;
}) {
  return (
    <section
      className={`rounded-2xl border border-ink-700/70 bg-ink-850/70 shadow-panel backdrop-blur-sm ${
        padded ? "p-5 sm:p-6" : ""
      } ${className}`}
    >
      {children}
    </section>
  );
}

export function SectionHeader({
  title,
  hint,
  action,
}: {
  title: string;
  hint?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="text-[15px] font-semibold tracking-tight text-slate-100">{title}</h2>
        {hint ? <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-slate-400">{hint}</p> : null}
      </div>
      {action}
    </div>
  );
}

type Tone = "positive" | "caution" | "negative" | "neutral" | "info";

const TONE_CLASS: Record<Tone, string> = {
  positive: "border-signal-500/40 bg-signal-500/10 text-signal-400",
  caution: "border-caution/40 bg-caution/10 text-caution",
  negative: "border-danger/40 bg-danger/10 text-danger",
  neutral: "border-ink-600 bg-ink-800 text-slate-300",
  info: "border-info/40 bg-info/10 text-info",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
}: {
  children: ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium uppercase tracking-wide ${TONE_CLASS[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function VerdictBadge({
  verdict,
  established,
}: {
  verdict?: "established" | "mixed" | "not_established" | "info";
  established?: boolean | null;
}) {
  if (established === true) {
    return (
      <Badge tone="positive">
        <Dot /> established
      </Badge>
    );
  }
  if (established === false) {
    return <Badge tone="caution">not established</Badge>;
  }
  if (verdict === "established") {
    return (
      <Badge tone="positive">
        <Dot /> established
      </Badge>
    );
  }
  if (verdict === "mixed") return <Badge tone="caution">partly established</Badge>;
  if (verdict === "not_established") return <Badge tone="caution">not established</Badge>;
  return <Badge tone="info">reference</Badge>;
}

function Dot() {
  return <span className="h-1.5 w-1.5 rounded-full bg-current" />;
}

export function Stat({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  tone?: Tone;
}) {
  const valueClass =
    tone === "positive"
      ? "text-signal-400"
      : tone === "caution"
        ? "text-caution"
        : tone === "negative"
          ? "text-danger"
          : "text-slate-100";
  return (
    <div>
      <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`tnum mt-1 text-2xl font-semibold ${valueClass}`}>{value}</div>
      {sub ? <div className="mt-1 text-[12px] text-slate-400">{sub}</div> : null}
    </div>
  );
}

export function Loading({ label = "Loading data" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-ink-700/60 bg-ink-850/60 px-4 py-3 text-sm text-slate-400">
      <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-ink-600 border-t-signal-400" />
      {label}
    </div>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
      <div className="font-medium">Could not reach the results API</div>
      <div className="mt-1 text-danger/80">{message}</div>
      <div className="mt-2 text-[12px] text-danger/70">
        Start the backend from <code className="font-mono">dashboard/backend</code> with{" "}
        <code className="font-mono">python -m uvicorn app.main:app --port 8000</code>.
      </div>
    </div>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-ink-700/70 bg-ink-900/60 px-4 py-3 text-[12.5px] leading-relaxed text-slate-400">
      {children}
    </div>
  );
}

export function Table({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`-mx-1 overflow-x-auto ${className}`}>
      <table className="grid-table w-full min-w-[720px] text-left text-[13px]">{children}</table>
    </div>
  );
}

export function Th({
  children,
  align = "left",
  className = "",
}: {
  children: ReactNode;
  align?: "left" | "right" | "center";
  className?: string;
}) {
  return (
    <th
      className={`border-b border-ink-700 px-3 py-2 text-[11px] font-medium uppercase tracking-wide text-slate-500 ${
        align === "right" ? "text-right" : align === "center" ? "text-center" : "text-left"
      } ${className}`}
    >
      {children}
    </th>
  );
}

export function Td({
  children,
  align = "left",
  className = "",
}: {
  children: ReactNode;
  align?: "left" | "right" | "center";
  className?: string;
}) {
  return (
    <td
      className={`border-b border-ink-800/80 px-3 py-2 align-middle text-slate-300 ${
        align === "right" ? "text-right tnum" : align === "center" ? "text-center" : "text-left"
      } ${className}`}
    >
      {children}
    </td>
  );
}

export function MethodTag({ method, label }: { method: string; label?: string }) {
  return (
    <span className="inline-flex items-center gap-2">
      <span
        className="h-2.5 w-2.5 shrink-0 rounded-sm"
        style={{ backgroundColor: methodColor(method) }}
        aria-hidden
      />
      <span className="text-slate-200">{label ?? method}</span>
    </span>
  );
}

export function KeyValue({ items }: { items: { k: string; v: ReactNode }[] }) {
  return (
    <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-2">
      {items.map((item) => (
        <div key={item.k}>
          <dt className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{item.k}</dt>
          <dd className="mt-0.5 text-[13px] leading-relaxed text-slate-300">{item.v}</dd>
        </div>
      ))}
    </dl>
  );
}
