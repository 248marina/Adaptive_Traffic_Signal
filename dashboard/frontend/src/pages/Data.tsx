import { useMemo, useState, type ReactNode } from "react";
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
import { fmtBytes, fmtInt, fmtTime } from "../lib/format";
import { useApi } from "../lib/useApi";

function resultTone(result: string) {
  if (result === "PASS") return "positive" as const;
  if (result === "WARN") return "caution" as const;
  if (result === "FAIL") return "negative" as const;
  return "info" as const;
}

/** A source-file link when the checkout has a repository URL, plain text otherwise. */
function FileLink({
  href,
  className,
  children,
}: {
  href: string | undefined;
  className?: string;
  children: ReactNode;
}) {
  if (!href) return <span className={className}>{children}</span>;
  return (
    <a href={href} target="_blank" rel="noreferrer" className={className}>
      {children}
    </a>
  );
}

/** Minimal renderer for the generated markdown tables: headings, tables, paragraphs. */
function MarkdownLite({ source }: { source: string }) {
  const blocks = useMemo(() => {
    const lines = source.split(/\r?\n/);
    const out: { type: "heading" | "paragraph" | "table"; text?: string; rows?: string[][] }[] = [];
    let tableRows: string[][] = [];
    const flushTable = () => {
      if (tableRows.length) {
        out.push({ type: "table", rows: tableRows });
        tableRows = [];
      }
    };
    for (const raw of lines) {
      const line = raw.trimEnd();
      if (line.startsWith("|")) {
        const cells = line
          .replace(/^\|/, "")
          .replace(/\|$/, "")
          .split("|")
          .map((cell) => cell.trim());
        if (cells.every((cell) => /^:?-{2,}:?$/.test(cell) || cell === "")) continue;
        tableRows.push(cells);
        continue;
      }
      flushTable();
      if (line.startsWith("### ")) out.push({ type: "heading", text: line.slice(4) });
      else if (line.startsWith("## ")) out.push({ type: "heading", text: line.slice(3) });
      else if (line.trim() !== "") out.push({ type: "paragraph", text: line });
    }
    flushTable();
    return out;
  }, [source]);

  return (
    <div className="space-y-4">
      {blocks.map((block, index) => {
        if (block.type === "heading") {
          return (
            <h3 key={index} className="pt-2 text-[13px] font-semibold uppercase tracking-wide text-slate-400">
              {block.text}
            </h3>
          );
        }
        if (block.type === "paragraph") {
          return (
            <p key={index} className="text-[12.5px] leading-relaxed text-slate-400">
              {block.text}
            </p>
          );
        }
        const [head, ...body] = block.rows ?? [];
        return (
          <Table key={index} className="min-w-[640px]">
            <thead>
              <tr>
                {(head ?? []).map((cell, i) => (
                  <Th key={i} align={i === 0 ? "left" : "right"}>
                    {cell}
                  </Th>
                ))}
              </tr>
            </thead>
            <tbody>
              {body.map((row, rowIndex) => (
                <tr key={rowIndex} className="hover:bg-ink-800/40">
                  {row.map((cell, cellIndex) => (
                    <Td key={cellIndex} align={cellIndex === 0 ? "left" : "right"}>
                      {cell}
                    </Td>
                  ))}
                </tr>
              ))}
            </tbody>
          </Table>
        );
      })}
    </div>
  );
}

export default function DataPage() {
  const { data, error, loading } = useApi(() => api.provenance(), "provenance");
  const [folder, setFolder] = useState<string>("all");

  const folders = useMemo(() => {
    const set = new Set<string>();
    for (const item of data?.inventory ?? []) set.add(item.path.split("/").slice(0, 2).join("/"));
    return ["all", ...Array.from(set).sort()];
  }, [data]);

  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} />;
  if (!data) return null;

  const inventory = data.inventory.filter(
    (item) => folder === "all" || item.path.startsWith(folder),
  );

  const repoFile = (path: string) =>
    data.repo.url
      ? `${data.repo.url}/blob/main/${encodeURIComponent(path).replace(/%2F/g, "/")}`
      : undefined;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Data and sources"
        title="Every number here comes from a file in the repository"
        subtitle="This page is the audit trail: the files the dashboard reads, the consistency checks the project runs, and the report tables they generate."
        right={
          <div className="flex flex-wrap gap-2">
            {data.repo.commit ? <Badge tone="neutral">commit {data.repo.commit.short}</Badge> : null}
            <a
              href={data.repo.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-full border border-ink-600 bg-ink-800 px-2.5 py-1 text-[11px] uppercase tracking-wide text-slate-300 hover:text-slate-100"
            >
              repository
            </a>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Panel>
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Newest result file</div>
          <div className="mt-1 text-[13px] text-slate-200">{fmtTime(data.freshness.newest)}</div>
          <div className="mt-1 font-mono text-[11px] text-slate-500">{data.freshness.newest_file ?? "n/a"}</div>
        </Panel>
        <Panel>
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Aggregates cover the runs</div>
          <div className="mt-1 text-[13px]">
            {data.freshness.coverage_ok === null ? (
              <span className="text-slate-400">not checked</span>
            ) : data.freshness.coverage_ok ? (
              <span className="text-signal-400">yes, every run is in the table</span>
            ) : (
              <span className="text-caution">no, the tables are behind the run data</span>
            )}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {data.freshness.detail ?? "run count in comparison_long.csv matches n_runs in the per-method table"}
          </div>
        </Panel>
        <Panel>
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Result files read</div>
          <div className="mt-1 text-[13px] text-slate-200">
            {data.inventory.length} data files, {data.images.count} figures
          </div>
          <div className="mt-1 text-[11px] text-slate-500">{fmtBytes(data.images.bytes)} of PNG figures</div>
        </Panel>
      </div>

      <Panel padded={false}>
        <div className="p-5 sm:p-6">
          <SectionHeader
            title="Consistency checks the project runs"
            hint="From comparison_analysis/outputs/data_checks.csv. A FAIL stops verify_outputs.py; a WARN is recorded but does not."
          />
        </div>
        <div className="overflow-x-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[720px]">
            <thead>
              <tr>
                <Th>Check</Th>
                <Th>Detail</Th>
                <Th align="right">Result</Th>
              </tr>
            </thead>
            <tbody>
              {data.checks.map((check, index) => (
                <tr key={index} className="hover:bg-ink-800/40">
                  <Td className="max-w-[320px]">{check.check}</Td>
                  <Td className="text-slate-400">{check.detail}</Td>
                  <Td align="right">
                    <Badge tone={resultTone(check.result)}>{check.result}</Badge>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </Panel>

      <Panel padded={false}>
        <div className="flex flex-wrap items-center justify-between gap-3 p-5 sm:p-6">
          <SectionHeader
            title="Files this dashboard reads"
            hint="Rows are the number of data rows in each CSV. Everything is read at request time, so a rerun appears here without a rebuild."
          />
          <div className="flex flex-wrap gap-1.5">
            {folders.map((item) => (
              <button
                key={item}
                onClick={() => setFolder(item)}
                className={`rounded-md px-2 py-0.5 text-[11px] transition-colors ${
                  folder === item ? "bg-ink-700 text-slate-100" : "bg-ink-800/60 text-slate-500 hover:text-slate-300"
                }`}
              >
                {item === "all" ? "All" : item}
              </button>
            ))}
          </div>
        </div>
        <div className="max-h-[520px] overflow-auto px-5 pb-5 sm:px-6">
          <Table className="min-w-[760px]">
            <thead>
              <tr>
                <Th>File</Th>
                <Th align="right">Rows</Th>
                <Th align="right">Size</Th>
                <Th align="right">Modified</Th>
              </tr>
            </thead>
            <tbody>
              {inventory.map((item) => (
                <tr key={item.path} className="hover:bg-ink-800/40">
                  <Td>
                    <FileLink
                      href={repoFile(item.path)}
                      className="font-mono text-[11.5px] text-slate-400 hover:text-signal-400"
                    >
                      {item.path}
                    </FileLink>
                  </Td>
                  <Td align="right">{item.rows === null ? "n/a" : fmtInt(item.rows)}</Td>
                  <Td align="right">{fmtBytes(item.bytes)}</Td>
                  <Td align="right" className="text-slate-500">
                    {fmtTime(item.modified)}
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel>
          <SectionHeader
            title="Report tables"
            hint="Generated from the same CSVs, so the report and this dashboard cannot drift apart."
            action={
              <FileLink
                href={repoFile("comparison_analysis/outputs/tables.md")}
                className="text-[11px] uppercase tracking-wide text-slate-400 hover:text-signal-400"
              >
                source
              </FileLink>
            }
          />
          <div className="max-h-[560px] overflow-auto pr-1">
            {data.tables_md ? (
              <MarkdownLite source={data.tables_md} />
            ) : (
              <Note>tables.md is not present in this checkout.</Note>
            )}
          </div>
          <div className="mt-2 text-[11px] text-slate-600">
            Scroll the panel for the remaining tables; the full file is linked above.
          </div>
        </Panel>

        <Panel>
          <SectionHeader
            title="Where to read the argument"
            hint="The written report and the data dictionary that describes every column."
          />
          <ul className="space-y-2 text-[13px]">
            {[
              { path: "comparison_analysis/REPORT.md", label: "Evaluation and comparison report" },
              { path: "docs/DATA_DICTIONARY.md", label: "Data dictionary: every result file, column by column" },
              { path: "explainability/RESULTS.md", label: "SHAP findings and their limits" },
              { path: "qlearning_agent/README.md", label: "Q-learning and the XAI surrogates" },
              { path: "ppo_agent/README.md", label: "PPO training and evaluation" },
            ].map((item) => (
              <li key={item.path}>
                <FileLink
                  href={repoFile(item.path)}
                  className="flex items-center justify-between gap-3 rounded-lg border border-ink-700/60 bg-ink-900/40 px-3 py-2 text-slate-300 hover:border-signal-500/40 hover:text-slate-100"
                >
                  <span>{item.label}</span>
                  <span className="font-mono text-[11px] text-slate-500">{item.path.split("/").pop()}</span>
                </FileLink>
              </li>
            ))}
          </ul>
          <Note>
            The dashboard never writes to the repository. It reads the committed files, so the report stays the
            record and this site is a second view of the same evidence.
          </Note>
        </Panel>
      </div>
    </div>
  );
}
