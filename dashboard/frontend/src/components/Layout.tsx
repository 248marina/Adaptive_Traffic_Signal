import type { ReactNode } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../lib/api";
import { fmtTime } from "../lib/format";
import { useApi } from "../lib/useApi";

const NAV = [
  { to: "/", label: "Overview", end: true, icon: "grid" },
  { to: "/comparison", label: "Comparison", end: false, icon: "bars" },
  { to: "/significance", label: "Significance", end: false, icon: "target" },
  { to: "/learning", label: "Learning and cost", end: false, icon: "trend" },
  { to: "/explainability", label: "Explainability", end: false, icon: "eye" },
  { to: "/data", label: "Data and sources", end: false, icon: "database" },
];

function Icon({ name }: { name: string }) {
  const common = {
    width: 16,
    height: 16,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };
  switch (name) {
    case "bars":
      return (
        <svg {...common}>
          <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />
        </svg>
      );
    case "target":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="8" />
          <circle cx="12" cy="12" r="3" />
        </svg>
      );
    case "trend":
      return (
        <svg {...common}>
          <path d="M3 17l6-6 4 4 7-7" />
          <path d="M14 8h6v6" />
        </svg>
      );
    case "eye":
      return (
        <svg {...common}>
          <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z" />
          <circle cx="12" cy="12" r="2.6" />
        </svg>
      );
    case "database":
      return (
        <svg {...common}>
          <ellipse cx="12" cy="6" rx="8" ry="3" />
          <path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6" />
          <path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <rect x="3" y="3" width="7" height="7" rx="1.5" />
          <rect x="14" y="3" width="7" height="7" rx="1.5" />
          <rect x="3" y="14" width="7" height="7" rx="1.5" />
          <rect x="14" y="14" width="7" height="7" rx="1.5" />
        </svg>
      );
  }
}

function TrafficMark() {
  return (
    <div className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-ink-700 bg-ink-850">
      <div className="flex flex-col gap-[3px]">
        <span className="h-1.5 w-1.5 rounded-full bg-danger/70" />
        <span className="h-1.5 w-1.5 rounded-full bg-caution/70" />
        <span className="h-1.5 w-1.5 rounded-full bg-signal-400" />
      </div>
    </div>
  );
}

export function Layout() {
  const { data } = useApi(() => api.overview(), "layout-overview");
  const commit = data?.freshness?.newest ? data.freshness : null;

  return (
    <div className="min-h-full lg:flex">
      <aside className="sticky top-0 z-20 border-b border-ink-800 bg-ink-900/80 backdrop-blur lg:h-screen lg:w-[248px] lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="flex items-center gap-3 px-5 py-5">
          <TrafficMark />
          <div className="leading-tight">
            <div className="text-[13px] font-semibold text-slate-100">Adaptive Traffic Signals</div>
            <div className="text-[11px] text-slate-500">SUMO 4x4 grid, RL study</div>
          </div>
        </div>

        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:overflow-visible">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] transition-colors ${
                  isActive
                    ? "bg-signal-500/12 text-signal-400 ring-1 ring-inset ring-signal-500/25"
                    : "text-slate-400 hover:bg-ink-800/70 hover:text-slate-200"
                }`
              }
            >
              <Icon name={item.icon} />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden px-5 py-4 lg:absolute lg:bottom-0 lg:block lg:w-full">
          <div className="space-y-2 border-t border-ink-800 pt-3 text-[11px] leading-relaxed text-slate-500">
            <div>
              <span className="text-slate-400">Source of truth:</span> the repository's result files,
              read on every request.
            </div>
            <div>
              <span className="text-slate-400">Newest file:</span>{" "}
              {commit ? fmtTime(commit.newest) : "loading"}
            </div>
            {commit?.coverage_ok === false ? (
              <div className="text-caution">Run data is newer than the per-method table.</div>
            ) : null}
          </div>
        </div>
      </aside>

      <main className="min-w-0 flex-1">
        <div className="mx-auto w-full max-w-[1360px] px-5 py-7 sm:px-8 sm:py-9">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  right,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: ReactNode;
  right?: ReactNode;
}) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div>
        {eyebrow ? (
          <div className="text-[11px] font-medium uppercase tracking-[0.14em] text-signal-500">{eyebrow}</div>
        ) : null}
        <h1 className="mt-1 text-[26px] font-semibold leading-tight tracking-tight text-slate-50">{title}</h1>
        {subtitle ? <p className="mt-2 max-w-3xl text-[13.5px] leading-relaxed text-slate-400">{subtitle}</p> : null}
      </div>
      {right}
    </header>
  );
}
