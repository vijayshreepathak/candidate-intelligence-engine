"use client";

import { Fragment, useMemo, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Search, Download, ChevronDown, ChevronRight } from "lucide-react";
import { Card, CardHeader, Tabs, Button, CopyButton } from "./design-system";
import { SkillsMergePanel } from "./skills-merge-panel";
import { downloadJson, flattenObject } from "@/lib/utils";
import {
  isUnionStrategy,
  incomingStatusLabel,
  resolveIncomingStatus,
  findSkillsDecision,
} from "@/lib/skill-merge";
import { ValueDisplay, TruncatedValue, formatDisplayValue } from "@/lib/value-renderer";
import type { MergeDecision } from "@/lib/api";

export function OutputViewer({ data, filename = "output.json" }: { data: Record<string, unknown>; filename?: string }) {
  const [tab, setTab] = useState("json");
  const [search, setSearch] = useState("");
  const [collapsed, setCollapsed] = useState(false);
  const flatRows = useMemo(() => flattenObject(data), [data]);
  const filtered = useMemo(() => {
    if (!search) return flatRows;
    const q = search.toLowerCase();
    return flatRows.filter((r) => r.key.toLowerCase().includes(q) || formatDisplayValue(r.value).toLowerCase().includes(q));
  }, [flatRows, search]);

  return (
    <Card>
      <CardHeader title="Output Preview" subtitle={`${flatRows.length} fields`} action={
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => setCollapsed(!collapsed)}>{collapsed ? <ChevronRight size={14} /> : <ChevronDown size={14} />}</Button>
          <CopyButton text={JSON.stringify(data, null, 2)} />
          <Button variant="ghost" size="sm" onClick={() => downloadJson(data, filename)}><Download size={14} /> Download</Button>
        </div>
      } />
      <AnimatePresence>
        {!collapsed && (
          <motion.div initial={{ height: 0 }} animate={{ height: "auto" }} exit={{ height: 0 }}>
            <div className="border-b border-[#23262d] px-5"><Tabs tabs={[{ id: "json", label: "JSON" }, { id: "table", label: "Table" }, { id: "tree", label: "Tree" }]} active={tab} onChange={setTab} /></div>
            {tab !== "json" && (
              <div className="border-b border-[#23262d] px-5 py-3">
                <div className="relative">
                  <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#5c6370]" />
                  <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search fields..." className="w-full rounded-md border border-[#23262d] bg-[#050505] py-2 pl-9 pr-3 text-sm text-white outline-none focus:border-[#00ff88]/30" />
                </div>
              </div>
            )}
            <div className="max-h-[480px] overflow-auto p-5">
              {tab === "json" && <pre className="font-mono text-xs leading-relaxed text-[#00ff88]/80 whitespace-pre-wrap">{JSON.stringify(data, null, 2)}</pre>}
              {tab === "table" && <DataTable rows={filtered} />}
              {tab === "tree" && <TreeView data={data} search={search} />}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}

function DataTable({ rows }: { rows: { key: string; value: unknown }[] }) {
  const [sortKey, setSortKey] = useState<"key" | "value">("key");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const sorted = useMemo(() => [...rows].sort((a, b) => {
    const av = sortKey === "key" ? a.key : formatDisplayValue(a.value);
    const bv = sortKey === "key" ? b.key : formatDisplayValue(b.value);
    return sortDir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
  }), [rows, sortKey, sortDir]);

  return (
    <table className="w-full text-sm">
      <thead className="sticky top-0 bg-[#0f1117]">
        <tr className="border-b border-[#23262d] text-left text-xs uppercase tracking-wider text-[#5c6370]">
          <th className="cursor-pointer pb-3 pr-4 hover:text-white" onClick={() => { setSortKey("key"); setSortDir(sortKey === "key" && sortDir === "asc" ? "desc" : "asc"); }}>Field</th>
          <th className="cursor-pointer pb-3 hover:text-white" onClick={() => { setSortKey("value"); setSortDir(sortKey === "value" && sortDir === "asc" ? "desc" : "asc"); }}>Value</th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((row) => (
          <tr key={row.key} className="border-b border-[#23262d]/50 transition-colors hover:bg-[#23262d]/30">
            <td className="py-2.5 pr-4 font-mono text-xs text-[#00ff88]">{row.key}</td>
            <td className="py-2.5 text-xs text-[#8b919a] max-w-md">
              <TruncatedValue value={row.value} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TreeView({ data, search, depth = 0 }: { data: unknown; search: string; depth?: number }) {
  if (data === null || data === undefined) return <span className="text-[#5c6370]">null</span>;
  if (Array.isArray(data)) return <div className="ml-4 border-l border-[#23262d] pl-4">{data.map((item, i) => <div key={i} className="py-1"><span className="text-[#5c6370] text-xs">[{i}]</span><TreeView data={item} search={search} depth={depth + 1} /></div>)}</div>;
  if (typeof data === "object") return (
    <div className={depth > 0 ? "ml-4 border-l border-[#23262d] pl-4" : ""}>
      {Object.entries(data as Record<string, unknown>).map(([k, v]) => {
        if (search && !k.toLowerCase().includes(search.toLowerCase())) return null;
        return (
          <div key={k} className="py-1">
            <span className="font-mono text-xs text-[#00ff88]">{k}</span>
            <span className="text-[#5c6370] mx-2">→</span>
            {typeof v === "object" && v !== null ? <TreeView data={v} search={search} depth={depth + 1} /> : <span className="font-mono text-xs text-white">{String(v)}</span>}
          </div>
        );
      })}
    </div>
  );
  return <span className="font-mono text-xs text-white">{String(data)}</span>;
}

function mergedResultCell(decision: MergeDecision) {
  const isUnion = isUnionStrategy(decision.strategy);
  if (isUnion && decision.merged_result?.label) {
    return (
      <div className="min-w-0">
        <p className="text-xs text-white truncate">{decision.merged_result.label}</p>
        {decision.merge_summary && (
          <p className="text-[10px] text-[#8b919a] mt-0.5 truncate">
            {decision.merge_summary.extracted} extracted · {decision.merge_summary.duplicates_removed} dupes removed
          </p>
        )}
      </div>
    );
  }
  if (isUnion && Array.isArray(decision.winner_value)) {
    return <p className="truncate" title={`${decision.winner_value.length} items merged`}>{decision.winner_value.length} items merged</p>;
  }
  if (isUnion && typeof decision.winner_value === "object" && decision.winner_value !== null) {
    return <div className="min-w-0 overflow-hidden"><ValueDisplay value={decision.winner_value} /></div>;
  }
  const text = `${decision.winner_source ? `${decision.winner_source}: ` : ""}${formatDisplayValue(decision.winner_value)}`;
  return <p className="truncate font-mono text-xs" title={text}>{text}</p>;
}

export function MergeDecisionsTable({ decisions }: { decisions: MergeDecision[] }) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const skillsDecision = findSkillsDecision(decisions);

  if (!decisions.length) return null;

  return (
    <div className="space-y-6">
      {skillsDecision?.skill_details && skillsDecision.skill_details.length > 0 && (
        <SkillsMergePanel decision={skillsDecision} />
      )}
      <Card>
        <CardHeader title="Merge Decisions" subtitle={`${decisions.length} field resolutions — click a row for incoming values`} />
        <div className="overflow-auto max-h-96">
          <table className="w-full text-sm table-fixed">
            <colgroup>
              <col style={{ width: "16%" }} />
              <col style={{ width: "22%" }} />
              <col style={{ width: "42%" }} />
              <col style={{ width: "20%" }} />
            </colgroup>
            <thead className="sticky top-0 z-10 bg-[#0f1117]">
              <tr className="border-b border-[#23262d] text-left text-xs uppercase tracking-wider text-[#5c6370]">
                <th className="px-5 py-3">Field</th>
                <th className="px-5 py-3">Strategy</th>
                <th className="px-5 py-3">Result</th>
                <th className="px-5 py-3">Field Confidence</th>
              </tr>
            </thead>
            <tbody>
              {decisions.map((d, i) => {
                const key = `${d.field}-${i}`;
                const isOpen = expanded === key;
                const isUnion = isUnionStrategy(d.strategy);

                return (
                  <Fragment key={key}>
                    <tr
                      className="border-b border-[#23262d]/50 hover:bg-[#23262d]/20 cursor-pointer"
                      onClick={() => setExpanded(isOpen ? null : key)}
                    >
                      <td className="px-5 py-3 font-mono text-xs text-[#00ff88] align-top">{d.field}</td>
                      <td className="px-5 py-3 text-xs text-[#8b919a] align-top whitespace-normal break-words leading-relaxed">{d.strategy.replace(/_/g, " ")}</td>
                      <td className="px-5 py-3 text-xs text-white align-top min-w-0 overflow-hidden" title={d.reason}>
                        {mergedResultCell(d)}
                      </td>
                      <td className="px-5 py-3 align-top">
                        <div className="flex items-center gap-2 min-w-[88px]">
                          <div className="h-1 flex-1 min-w-0 rounded-full bg-[#23262d]">
                            <div className="h-full rounded-full bg-[#00ff88]" style={{ width: `${d.confidence * 100}%` }} />
                          </div>
                          <span className="text-xs tabular-nums text-[#8b919a] shrink-0">{(d.confidence * 100).toFixed(0)}%</span>
                        </div>
                      </td>
                    </tr>
                    {isOpen && d.candidates_considered && d.candidates_considered.length > 0 && (
                      <tr className="bg-[#050505]">
                        <td colSpan={4} className="px-5 py-3">
                          <p className="text-[10px] uppercase text-[#5c6370] mb-2">
                            Incoming Values {isUnion ? "(Union — no winner/loser)" : ""}
                          </p>
                          <div className="space-y-1">
                            {d.candidates_considered.map((c, j) => {
                              if (isUnion) {
                                const status = resolveIncomingStatus(c, true);
                                const displayValue = c.normalized ?? c.canonical_name ?? c.value;
                                return (
                                  <div
                                    key={j}
                                    className={`flex justify-between gap-4 text-xs py-1.5 px-2 rounded ${
                                      status === "filtered" ? "text-[#5c6370]" : "text-[#8b919a]"
                                    } ${status === "included" ? "bg-[#00ff88]/5 border border-[#00ff88]/10" : ""}`}
                                  >
                                    <span className="min-w-0 flex-1">
                                      <span className="text-[#ffd54a]">{c.source}</span>
                                      {" — "}
                                      <span className="font-mono break-all" title={formatDisplayValue(displayValue)}>
                                        <ValueDisplay value={displayValue} mono />
                                      </span>
                                    </span>
                                    <span className="shrink-0">
                                      {incomingStatusLabel(status)}
                                      {c.confidence != null ? ` (${(c.confidence * 100).toFixed(0)}%)` : ""}
                                    </span>
                                  </div>
                                );
                              }

                              const isWinner =
                                c.source === d.winner_source ||
                                String(c.value) === String(d.winner_value);
                              return (
                                <div
                                  key={j}
                                  className={`flex justify-between text-xs py-1 px-2 rounded ${
                                    isWinner ? "bg-[#00ff88]/10 border border-[#00ff88]/20" : "text-[#8b919a]"
                                  }`}
                                >
                                  <span className="min-w-0 flex-1">
                                    <span className="text-[#ffd54a]">{c.source}</span>
                                    {" — "}
                                    <span className="font-mono break-all" title={formatDisplayValue(c.value)}>
                                      <ValueDisplay value={c.value} mono />
                                    </span>
                                  </span>
                                  <span className="shrink-0">
                                    {isWinner ? "✓ Winner" : "Loser"}
                                    {c.confidence != null ? ` (${(c.confidence * 100).toFixed(0)}%)` : ""}
                                  </span>
                                </div>
                              );
                            })}
                          </div>
                          <p className="text-xs text-[#8b919a] mt-2 italic">{d.reason}</p>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function LogPanel({ logs }: { logs: string[] }) {
  return (
    <Card>
      <CardHeader title="Recent Logs" subtitle="Pipeline execution events" />
      <div className="max-h-48 overflow-auto p-4 font-mono text-xs">
        {logs.length === 0 ? <p className="text-[#5c6370]">No logs yet. Run the pipeline to see events.</p> : logs.map((log, i) => (
          <div key={i} className="py-1 text-[#8b919a] border-b border-[#23262d]/30 last:border-0"><span className="text-[#5c6370]">[{String(i + 1).padStart(2, "0")}]</span> {log}</div>
        ))}
      </div>
    </Card>
  );
}
