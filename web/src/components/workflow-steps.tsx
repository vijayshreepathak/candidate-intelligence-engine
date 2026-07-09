"use client";

import { useState, useEffect, useCallback } from "react";
import { motion } from "framer-motion";
import { Play, AlertTriangle, Search, GitBranch, ArrowLeftRight, Download } from "lucide-react";
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { api, VisualizeResponse, ExplainResponse, InspectResponse, ValidateResponse, DiffResponse } from "@/lib/api";
import { useWorkflow } from "./workflow-context";
import {
  Button, Select, MetricCard, ErrorBanner, Skeleton, Badge, ProgressBar,
  ConfidenceBar, Card, CardHeader, EmptyState,
} from "./design-system";
import { OutputViewer, MergeDecisionsTable, LogPanel } from "./output-viewer";
import { SkillsMergePanel } from "./skills-merge-panel";
import { ValueDisplay, formatDisplayValue } from "@/lib/value-renderer";
import { PipelineDAG } from "./pipeline-dag";
import { InfoTip } from "./info-tip";
import { cn, formatPercent, downloadJson } from "@/lib/utils";

/* ─── SOURCES ─── */
export function SourcesStep() {
  const { config, setConfig, configs, inputs, selectedInputs, setSelectedInputs, result, setResult, apiOk, apiError, refreshData, loading, setStep } = useWorkflow();
  const [runLoading, setRunLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [logs, setLogs] = useState<string[]>([]);

  const handleRun = useCallback(async () => {
    setRunLoading(true);
    setError("");
    setProgress(0);
    setLogs(["Pipeline started"]);
    const interval = setInterval(() => setProgress((p) => Math.min(p + 15, 90)), 200);
    try {
      const res = await api.run(config, selectedInputs.length ? selectedInputs : undefined);
      setResult(res);
      setProgress(100);
      setLogs((l) => [...l, `Processed ${res.summary.processed} candidate(s)`, `Completed in ${res.summary.duration_ms.toFixed(1)}ms`]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Pipeline failed");
    } finally {
      clearInterval(interval);
      setRunLoading(false);
    }
  }, [config, selectedInputs, setResult]);

  if (loading) return <div className="grid grid-cols-2 gap-4">{[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-24" />)}</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            Configure Sources
            <InfoTip title="Sources" text="Select projection config and input files. The pipeline ingests all selected sources in parallel." features={["5 connector types", "Parallel extraction", "Auto identity grouping"]} />
          </h2>
          <p className="text-sm text-[#8b919a] mt-1">Select inputs and run the transformation pipeline</p>
        </div>
        {apiOk ? <Badge variant="success">API Connected</Badge> : <Badge variant="error">API Offline</Badge>}
      </div>

      {apiError && <ErrorBanner message={apiError} />}

      <div className="rounded-xl border border-[#23262d] bg-[#0f1117] p-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <label className="text-xs font-medium uppercase tracking-wider text-[#5c6370]">Projection Config</label>
              <InfoTip text="JSON config that controls output field selection, renaming, and missing strategies." />
            </div>
            <Select value={config} onChange={setConfig} options={configs.map((c) => ({ value: c.name, label: c.name }))} />
          </div>
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-medium uppercase tracking-wider text-[#5c6370]">
                Input Sources ({selectedInputs.length}/{inputs.length})
              </label>
              <InfoTip text="Each file is auto-detected and routed to the correct connector." />
            </div>
            {inputs.length === 0 ? (
              <EmptyState title="No inputs found" description="Ensure API is running and sample_inputs exist." action={<Button variant="secondary" size="sm" onClick={refreshData}>Retry</Button>} />
            ) : (
              <div className="grid grid-cols-2 gap-2 max-h-40 overflow-y-auto">
                {inputs.map((inp) => (
                  <label key={inp.name} className={cn(
                    "flex items-center gap-2 rounded-md border px-3 py-2 cursor-pointer transition-all text-sm",
                    selectedInputs.includes(inp.name) ? "border-[#00ff88]/40 bg-[#00ff88]/5" : "border-[#23262d] hover:border-[#3a3f4b]"
                  )}>
                    <input type="checkbox" checked={selectedInputs.includes(inp.name)} onChange={() => setSelectedInputs(selectedInputs.includes(inp.name) ? selectedInputs.filter((x) => x !== inp.name) : [...selectedInputs, inp.name])} className="accent-[#00ff88]" />
                    <div className="min-w-0"><p className="text-xs text-white truncate">{inp.name}</p><p className="text-[10px] text-[#ffd54a]">{inp.connector}</p></div>
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Run button close to config box */}
        <div className="mt-6 flex items-center gap-3 pt-4 border-t border-[#23262d]">
          <Button onClick={handleRun} disabled={runLoading || !apiOk || selectedInputs.length === 0}>
            <Play size={14} /> {runLoading ? "Running..." : "Run Pipeline"}
          </Button>
          {result && (
            <Button variant="secondary" size="sm" onClick={() => {
            const params = new URLSearchParams(window.location.search);
            params.set("step", "merge");
            window.history.replaceState(null, "", `/?${params.toString()}`);
            setStep("merge");
          }}>
              Next: Visualize Merge →
            </Button>
          )}
          <InfoTip text="Runs full pipeline: extract → normalize → identity → merge → project → validate" />
        </div>

        {runLoading && (
          <div className="mt-4">
            <ProgressBar value={progress} />
            <div className="flex gap-2 mt-2">{["Connect", "Extract", "Merge", "Project"].map((s, i) => (
              <Badge key={s} variant={progress > i * 25 ? "success" : "muted"}>{s}</Badge>
            ))}</div>
          </div>
        )}
      </div>

      {error && <ErrorBanner message={error} />}
      {result && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricCard label="Processed" value={result.summary.processed} trend="up" />
            <MetricCard label="Overall Confidence" value={formatPercent(result.summary.average_confidence)} trend="up" />
            <MetricCard label="Duration" value={`${result.summary.duration_ms.toFixed(0)}ms`} />
            <MetricCard label="Warnings" value={result.summary.warnings} />
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <MergeDecisionsTable decisions={result.summary.merge_decisions} />
            <LogPanel logs={logs} />
          </div>
          {result.results[0] && <OutputViewer data={result.results[0]} />}
        </motion.div>
      )}
    </div>
  );
}

/* ─── EXTRACTION ─── */
export function ExtractionStep() {
  const { inputs, config, selectedInputs } = useWorkflow();
  const [filename, setFilename] = useState("");
  const [data, setData] = useState<InspectResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const options = inputs.map((i) => ({ value: i.name, label: `${i.name} (${i.connector})` }));

  const inspect = async (file: string) => {
    if (!file) return;
    setLoading(true);
    setError("");
    try { setData(await api.inspect(file)); }
    catch (e) { setError(e instanceof Error ? e.message : "Failed"); }
    finally { setLoading(false); }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold text-white flex items-center gap-2">
        Extraction Inspector <InfoTip text="Examine raw field extraction from a single source before merge." features={["Per-field confidence", "Entity categorization", "Validation errors"]} />
      </h2>
      <div className="flex gap-3 max-w-lg">
        <div className="flex-1">
          <Select label="Source File" value={filename || (inputs[0]?.name ?? "")} onChange={(v) => { setFilename(v); inspect(v); }} options={options} placeholder="Select file..." />
        </div>
        <div className="flex items-end"><Button onClick={() => inspect(filename || inputs[0]?.name)} disabled={loading}><Search size={14} /> Inspect</Button></div>
      </div>
      {error && <ErrorBanner message={error} />}
      {loading && <Skeleton className="h-64" />}
      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <div className="grid grid-cols-4 gap-4 mb-6">
            <MetricCard label="Connector" value={data.connector} />
            <MetricCard label="Type" value={data.source_type} />
            <MetricCard label="Fields" value={data.fields.length} />
            <MetricCard label="Duration" value={`${data.duration_ms.toFixed(1)}ms`} />
          </div>
          <Card>
            <CardHeader title="Extracted Fields" subtitle={`${data.fields.length} detected`} />
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-[#0f1117]"><tr className="border-b border-[#23262d] text-xs uppercase text-[#5c6370]"><th className="px-5 py-3 text-left">Field</th><th className="px-5 py-3 text-left">Value</th><th className="px-5 py-3 w-36">Extraction Confidence</th></tr></thead>
              <tbody>
                {data.fields.map((f, i) => (
                  <tr key={`${f.name}-${i}`} className="border-b border-[#23262d]/50 hover:bg-[#23262d]/20">
                    <td className="px-5 py-2.5 font-mono text-xs text-[#00ff88]">{f.name}</td>
                    <td className="px-5 py-2.5 text-xs text-[#8b919a] truncate max-w-sm">{f.value}</td>
                    <td className="px-5 py-2.5"><ConfidenceBar value={f.confidence} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </motion.div>
      )}
    </div>
  );
}

/* ─── MERGE (Visualize) ─── */
export function MergeStep() {
  const { config, selectedInputs, result } = useWorkflow();
  const [data, setData] = useState<VisualizeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setData(await api.visualize(config, selectedInputs.length ? selectedInputs : undefined)); }
    catch (e) { setError(e instanceof Error ? e.message : "Failed"); }
    finally { setLoading(false); }
  }, [config, selectedInputs]);

  useEffect(() => {
    if (result) load();
  }, [result, load]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">
          Merge Visualization <InfoTip text="Interactive DAG showing all 11 pipeline layers. Hover or click nodes for inline details." features={["Hover popovers", "Click to pin", "Green/yellow layers"]} />
        </h2>
        <Button onClick={load} disabled={loading}><GitBranch size={14} /> {loading ? "Loading..." : "Load DAG"}</Button>
      </div>
      {error && <ErrorBanner message={error} />}
      {loading && <Skeleton className="h-96" />}
      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
          <PipelineDAG timeline={data.timeline} summary={data.summary} />
          <MergeDecisionsTable decisions={data.merge_decisions} />
        </motion.div>
      )}
      {!data && !loading && !result && (
        <div className="rounded-lg border border-[#ffd54a]/30 bg-[#ffd54a]/5 px-4 py-3 text-sm text-[#ffd54a]">Run the pipeline in Sources first to populate merge data.</div>
      )}
      {!data && !loading && result && (
        <div className="text-center py-12">
          <p className="text-[#8b919a] text-sm mb-4">Loading pipeline visualization...</p>
        </div>
      )}
    </div>
  );
}

/* ─── EXPLAIN ─── */
export function ExplainStep() {
  const { config, selectedInputs } = useWorkflow();
  const [field, setField] = useState("primary_email");
  const [data, setData] = useState<ExplainResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const FIELDS = ["primary_email", "full_name", "primary_phone", "headline", "skills", "years_experience"];

  const explain = async () => {
    setLoading(true);
    setError("");
    try { setData(await api.explain(config, field, selectedInputs.length ? selectedInputs : undefined)); }
    catch (e) { setError(e instanceof Error ? e.message : "Failed"); }
    finally { setLoading(false); }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold text-white flex items-center gap-2">
        Explainability <InfoTip text="Understand why each field value was selected — full provenance and merge reasoning." />
      </h2>
      <div className="flex gap-3">
        <div className="w-48"><Select label="Field" value={field} onChange={setField} options={FIELDS.map((f) => ({ value: f, label: f }))} /></div>
        <div className="flex items-end"><Button onClick={explain} disabled={loading}>Explain</Button></div>
      </div>
      {error && <ErrorBanner message={error} />}
      {loading && <Skeleton className="h-48" />}
      {data && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricCard label="Field" value={data.field} />
            <MetricCard label="Value" value={formatDisplayValue(data.value)} title={formatDisplayValue(data.value)} />
            <MetricCard label="Field Confidence" value={data.field_confidence != null ? formatPercent(data.field_confidence) : "—"} trend="up" />
            <MetricCard label="Overall Confidence" value={formatPercent(data.overall_confidence)} trend="up" />
          </div>
          {data.is_union_merge && data.field === "skills" && data.skill_details && (
            <SkillsMergePanel decision={{
              field: "skills",
              strategy: "union",
              winner_source: null,
              winner_value: data.value,
              reason: data.reason || "",
              confidence: data.field_confidence ?? 0,
              merge_summary: data.merge_summary ?? undefined,
              skill_details: data.skill_details,
            }} />
          )}
          <Card className="p-5 space-y-3">
            <div className="grid grid-cols-2 gap-4 text-sm">
              {!data.is_union_merge && (
                <div><p className="text-[10px] uppercase text-[#5c6370]">Winning Source</p><p className="text-[#00ff88] font-medium">{data.winning_source || "—"}</p></div>
              )}
              {data.is_union_merge && (
                <div><p className="text-[10px] uppercase text-[#5c6370]">Merge Type</p><p className="text-[#00ff88] font-medium">Union — all included</p></div>
              )}
              <div><p className="text-[10px] uppercase text-[#5c6370]">Merge Strategy</p><p className="text-white">{data.merge_strategy || "—"}</p></div>
              <div className="col-span-2"><p className="text-[10px] uppercase text-[#5c6370]">Reason</p><p className="text-[#8b919a]">{data.reason || data.explanation}</p></div>
              {data.normalization_applied && data.normalization_applied.length > 0 && (
                <div className="col-span-2"><p className="text-[10px] uppercase text-[#5c6370]">Normalization Applied</p>
                  <div className="flex gap-1 mt-1 flex-wrap">{data.normalization_applied.map((s) => <Badge key={s} variant="warning">{s}</Badge>)}</div>
                </div>
              )}
            </div>
            {data.alternative_sources && data.alternative_sources.length > 0 && !data.is_union_merge && (
              <div className="border-t border-[#23262d] pt-3">
                <p className="text-xs uppercase text-[#5c6370] mb-2">Alternative Sources</p>
                {data.alternative_sources.map((a, i) => (
                  <div key={i} className="flex justify-between text-xs py-1"><span className="text-[#ffd54a]">{a.source}</span><span className="text-[#8b919a] font-mono truncate max-w-xs" title={formatDisplayValue(a.value)}>{formatDisplayValue(a.value)}</span></div>
                ))}
              </div>
            )}
          </Card>
          {data.provenance.map((p, i) => (
            <Card key={`${p.source}-${String(p.value)}-${i}`} className="p-4 overflow-hidden">
              <div className="flex items-center gap-2 mb-3 flex-wrap">
                {(p.sources && p.sources.length > 0 ? p.sources : [p.source]).map((src) => (
                  <Badge key={src} variant="success">{src}</Badge>
                ))}
                <span className="text-sm text-white">{p.method}</span>
                {p.agreement_count != null && p.total_sources != null && (
                  <Badge variant="muted">{p.agreement_count}/{p.total_sources} sources</Badge>
                )}
              </div>
              <div className="rounded-md border border-[#23262d] bg-[#050505] px-3 py-2 mb-3 min-w-0 overflow-hidden">
                <p className="text-[10px] uppercase text-[#5c6370] mb-1">Value</p>
                <div className="text-xs text-[#8b919a] break-all"><ValueDisplay value={p.value} /></div>
              </div>
              {(p.pipeline_chain || p.chain) && (
                <div className="flex gap-1 flex-wrap mb-3">
                  {(p.pipeline_chain || p.chain)!.map((s) => <Badge key={s} variant="warning">{s}</Badge>)}
                </div>
              )}
              <ConfidenceBar value={p.confidence} label="Field Confidence" breakdown={p.confidence_breakdown} />
            </Card>
          ))}
        </motion.div>
      )}
    </div>
  );
}

/* ─── VALIDATE ─── */
export function ValidateStep() {
  const { config } = useWorkflow();
  const [data, setData] = useState<ValidateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const validate = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await api.validate(config));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Validation failed");
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">Validate Config <InfoTip text="Check projection configuration for schema errors and missing fields." /></h2>
        <Button onClick={validate} disabled={loading}>Validate</Button>
      </div>
      {error && <ErrorBanner message={error} />}
      {loading && <Skeleton className="h-32" />}
      {data && (
        <div className="space-y-4">
          <Card className={data.valid ? "border-[#00ff88]/30" : "border-[#ff4d6a]/30"}>
            <div className="p-6">
              <p className="text-lg font-semibold text-white">
                {data.valid ? "✓ Config Valid" : "✗ Config Invalid"}
                {data.checks_passed != null && data.checks_total != null && (
                  <span className="ml-2 text-sm text-[#ffd54a]">{data.checks_passed}/{data.checks_total} Checks Passed</span>
                )}
              </p>
              <p className="text-sm text-[#8b919a]">{data.validated_fields} projection fields configured</p>
            </div>
          </Card>
          {data.checks && (
            <Card>
              <CardHeader title="Validation Checklist" subtitle="Config and schema compliance" />
              <div className="divide-y divide-[#23262d]">
                {data.checks.map((c) => (
                  <div key={c.name} className="flex items-center justify-between px-5 py-3">
                    <div className="flex items-center gap-3">
                      <span className={c.passed ? "text-[#00ff88]" : "text-[#ff4d6a]"}>{c.passed ? "✓" : "✗"}</span>
                      <span className="text-sm text-white">{c.name}</span>
                    </div>
                    <span className="text-xs text-[#8b919a]">{c.detail}</span>
                  </div>
                ))}
              </div>
            </Card>
          )}
          {data.errors.map((e, i) => <p key={i} className="text-sm text-[#ff4d6a]">{e}</p>)}
          {data.warnings.map((w, i) => <p key={i} className="text-sm text-[#ffd54a]">{w}</p>)}
        </div>
      )}
    </div>
  );
}

/* ─── EXPORT ─── */
export function ExportStep() {
  const { config, selectedInputs, result } = useWorkflow();
  const [diff, setDiff] = useState<DiffResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const loadDiff = async () => {
    setLoading(true);
    try { setDiff(await api.diff(config, selectedInputs.length ? selectedInputs : undefined)); }
    finally { setLoading(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">
          Export <InfoTip text="Compare canonical vs projected output and download final JSON." features={["Side-by-side diff", "JSON download", "Copy to clipboard"]} />
        </h2>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={loadDiff} disabled={loading}><ArrowLeftRight size={14} /> Diff</Button>
          {result?.results[0] && (
            <Button onClick={() => downloadJson(result.results[0], "candidate_profile.json")}><Download size={14} /> Download JSON</Button>
          )}
        </div>
      </div>
      {result?.results[0] && <OutputViewer data={result.results[0]} filename="candidate_profile.json" />}
      {loading && <Skeleton className="h-48" />}
      {diff && (
        <Card>
          <CardHeader title="Canonical → Projected Diff" subtitle={`${diff.canonical_field_count} → ${diff.projected_field_count} fields`} />
          <table className="w-full text-sm">
            <thead><tr className="border-b border-[#23262d] text-xs uppercase text-[#5c6370]"><th className="px-5 py-3 text-left">Field</th><th className="px-5 py-3">Canonical</th><th className="px-5 py-3">Projected</th><th className="px-5 py-3 text-left">Status</th></tr></thead>
            <tbody>
              {diff.diff.map((d) => (
                <tr key={d.field} className="border-b border-[#23262d]/50 hover:bg-[#23262d]/20">
                  <td className="px-5 py-2 font-mono text-xs text-white">{d.field}</td>
                  <td className="px-5 py-2 text-center">{d.in_canonical ? <span className="text-[#00ff88]">✓</span> : "—"}</td>
                  <td className="px-5 py-2 text-center">{d.in_projected ? <span className="text-[#00ff88]">✓</span> : "—"}</td>
                  <td className="px-5 py-2"><Badge variant={d.status === "mapped" ? "success" : d.status === "added" ? "warning" : "error"}>{d.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
