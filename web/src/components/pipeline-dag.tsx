"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "./design-system";
import { InfoTip } from "./info-tip";
import { cn } from "@/lib/utils";

export const DAG_NODES = [
  { id: "connectors", label: "Connectors", description: "Load and validate heterogeneous source files via plugin architecture.", features: ["Auto-detect file type", "5 built-in connectors", "Recoverable errors"], layer: 0, color: "green" as const },
  { id: "extraction", label: "Extraction", description: "Parse raw data into strongly-typed ExtractedCandidate records.", features: ["Per-field confidence", "Warnings & errors", "No raw JSON passthrough"], layer: 1, color: "yellow" as const },
  { id: "canonicalization", label: "Canonicalization", description: "Map source-specific field names to internal canonical schema.", features: ["ATS field mapping", "Column normalization", "Type coercion"], layer: 2, color: "green" as const },
  { id: "normalization", label: "Normalization", description: "E.164 phones, skill synonyms, email validation, date parsing.", features: ["13 normalizers", "Fuzzy skill matching", "LRU cache"], layer: 3, color: "yellow" as const },
  { id: "identity", label: "Identity Resolution", description: "Group records by email, phone, GitHub, LinkedIn, name similarity.", features: ["Union-find clustering", "Configurable thresholds", "Cross-source matching"], layer: 4, color: "green" as const },
  { id: "merge", label: "Merge", description: "Policy-driven field fusion with explainable per-field decisions.", features: ["Union / highest confidence", "Source priority weights", "Merge decision report"], layer: 5, color: "yellow" as const },
  { id: "confidence", label: "Confidence", description: "Compute explainable scores combining source weight, agreement, completeness.", features: ["Per-field formula", "Cross-source agreement", "Overall profile score"], layer: 6, color: "green" as const },
  { id: "provenance", label: "Provenance", description: "Build complete audit trail with transformation chains.", features: ["Source → method → value", "Transformation chain", "Toggleable in output"], layer: 7, color: "yellow" as const },
  { id: "projection", label: "Projection", description: "Apply runtime JSON config to select, rename, and shape output fields.", features: ["Field selection", "Path mapping", "Missing strategies"], layer: 8, color: "green" as const },
  { id: "validation", label: "Validation", description: "Schema and data integrity checks on canonical and projected output.", features: ["Config validation", "E.164 check", "Required fields"], layer: 9, color: "yellow" as const },
  { id: "output", label: "Output", description: "Deliver deterministic JSON profile with confidence and provenance.", features: ["Deterministic", "JSON/Table/Tree views", "Download & copy"], layer: 10, color: "green" as const },
];

function NodeDetailPanel({
  node,
  pinned,
  detail,
  side,
}: {
  node: (typeof DAG_NODES)[number];
  pinned: boolean;
  detail: ReturnType<typeof getDetail>;
  side: "left" | "right";
}) {
  const accent = node.color === "green" ? "text-[#00ff88]" : "text-[#ffd54a]";
  const border = node.color === "green" ? "border-[#00ff88]/30" : "border-[#ffd54a]/30";

  return (
    <div className="space-y-3 text-sm">
      <p className={cn("text-xs font-semibold", accent)}>
        {node.label} {pinned && <span className="text-[#5c6370] font-normal">(pinned)</span>}
      </p>
      <p className="text-xs text-[#8b919a]">{detail.description}</p>
      <div className="grid grid-cols-2 gap-2">
        {detail.input && (
          <div className="rounded bg-[#050505] border border-[#23262d] px-2 py-1.5">
            <p className="text-[10px] text-[#5c6370]">Input</p>
            <p className="text-xs text-white font-mono">{detail.input}</p>
          </div>
        )}
        {detail.output && (
          <div className="rounded bg-[#050505] border border-[#23262d] px-2 py-1.5">
            <p className="text-[10px] text-[#5c6370]">Output</p>
            <p className="text-xs text-white font-mono">{detail.output}</p>
          </div>
        )}
        {detail.time && (
          <div className="rounded bg-[#050505] border border-[#23262d] px-2 py-1.5">
            <p className="text-[10px] text-[#5c6370]">Time</p>
            <p className="text-xs text-white font-mono">{detail.time}</p>
          </div>
        )}
        {detail.confidence !== undefined && (
          <div className="rounded bg-[#050505] border border-[#23262d] px-2 py-1.5">
            <p className="text-[10px] text-[#5c6370]">Confidence</p>
            <p className="text-xs text-[#00ff88] font-mono">{(detail.confidence * 100).toFixed(1)}%</p>
          </div>
        )}
      </div>
      {detail.warnings !== undefined && detail.warnings > 0 && (
        <p className="text-xs text-[#ffd54a]">⚠ {detail.warnings} warning(s)</p>
      )}
      <ul className="space-y-1 border-t border-[#23262d] pt-2">
        {detail.features.map((f) => (
          <li key={f} className="text-[10px] text-[#8b919a] flex gap-1">
            <span className="text-[#ffd54a]">→</span>{f}
          </li>
        ))}
      </ul>
      {/* Arrow pointing toward node */}
      <div
        className={cn(
          "absolute top-1/2 -translate-y-1/2 h-3 w-3 rotate-45 bg-[#0f1117]",
          side === "right"
            ? `-left-1.5 border-l border-b ${border}`
            : `-right-1.5 border-r border-t ${border}`
        )}
      />
    </div>
  );
}

function getDetail(
  id: string,
  timeline?: { stage: string; status: string; details: string }[],
  summary?: { warnings: number; average_confidence: number; duration_ms: number; sources_processed: string[] }
) {
  const node = DAG_NODES.find((n) => n.id === id);
  const tl = timeline?.find((t) => {
    const label = node?.label.toLowerCase() || "";
    const stage = t.stage.toLowerCase();
    return stage.includes(id) || stage.includes(label.split(" ")[0]);
  });
  const stageDetails = tl?.details;
  return {
    description: node?.description || "",
    features: node?.features || [],
    input: id === "connectors" ? `${summary?.sources_processed?.length || 0} sources` : undefined,
    output: stageDetails,
    time: id === "output" ? `${summary?.duration_ms?.toFixed(1) || 0}ms total` : undefined,
    warnings: summary?.warnings,
    confidence: id === "output" || id === "confidence" ? summary?.average_confidence : undefined,
  };
}

export function PipelineDAG({
  timeline,
  summary,
}: {
  timeline?: { stage: string; status: string; details: string }[];
  summary?: { warnings: number; average_confidence: number; duration_ms: number; sources_processed: string[] };
}) {
  const [hovered, setHovered] = useState<string | null>(null);
  const [pinned, setPinned] = useState<string | null>(null);

  const active = pinned || hovered;

  const togglePin = (id: string) => setPinned(pinned === id ? null : id);

  return (
    <div className="relative">
      <div className="rounded-xl border border-[#23262d] bg-[#0f1117] py-8 px-6 sm:px-24 md:px-36 overflow-visible">
        <div className="flex flex-col items-center gap-0 min-w-[280px] max-w-sm mx-auto">
          {DAG_NODES.map((node, i) => {
            const isActive = active === node.id;
            const side: "left" | "right" = i % 2 === 0 ? "right" : "left";
            const borderColor = node.color === "green" ? "border-[#00ff88]/40" : "border-[#ffd54a]/40";
            const glowColor = node.color === "green" ? "shadow-[0_0_16px_rgba(0,255,136,0.12)]" : "shadow-[0_0_16px_rgba(255,213,74,0.12)]";
            const panelBorder = node.color === "green" ? "border-[#00ff88]/30" : "border-[#ffd54a]/30";

            return (
              <div key={node.id} className="flex flex-col items-center w-full">
                <motion.div
                  className="relative w-full"
                  onMouseEnter={() => setHovered(node.id)}
                  onMouseLeave={() => { if (pinned !== node.id) setHovered(null); }}
                >
                  <div
                    role="button"
                    tabIndex={0}
                    onClick={() => togglePin(node.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        togglePin(node.id);
                      }
                    }}
                    className={cn(
                      "w-full rounded-lg border px-4 py-3 text-left transition-all cursor-pointer",
                      isActive
                        ? `${borderColor} bg-[#050505] ${glowColor}`
                        : "border-[#23262d] bg-[#050505] hover:border-[#3a3f4b]"
                    )}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-white">{node.label}</span>
                        <InfoTip text={node.description} features={node.features} />
                      </div>
                      <Badge variant={node.color === "green" ? "success" : "warning"}>L{node.layer}</Badge>
                    </div>
                  </div>

                  {/* Side popover — alternates left / right so graph stays visible */}
                  <AnimatePresence>
                    {isActive && (
                      <motion.div
                        initial={{ opacity: 0, x: side === "right" ? -16 : 16, scale: 0.96 }}
                        animate={{ opacity: 1, x: 0, scale: 1 }}
                        exit={{ opacity: 0, x: side === "right" ? -16 : 16, scale: 0.96 }}
                        transition={{ duration: 0.2 }}
                        className={cn(
                          "absolute top-1/2 -translate-y-1/2 z-30 w-64 sm:w-72 rounded-lg border p-4 shadow-2xl bg-[#0f1117] pointer-events-none",
                          panelBorder,
                          side === "right" ? "left-full ml-4" : "right-full mr-4"
                        )}
                      >
                        <NodeDetailPanel
                          node={node}
                          pinned={pinned === node.id}
                          detail={getDetail(node.id, timeline, summary)}
                          side={side}
                        />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>

                {i < DAG_NODES.length - 1 && (
                  <div className="flex flex-col items-center py-2">
                    <div className={cn("h-5 w-px", node.color === "green" ? "bg-[#00ff88]/30" : "bg-[#ffd54a]/30")} />
                    <div className={cn("text-xs", node.color === "green" ? "text-[#00ff88]/50" : "text-[#ffd54a]/50")}>▼</div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
      <p className="mt-3 text-center text-[10px] text-[#5c6370]">
        Hover or click a node to inspect • Click again to pin • Details appear alternating left &amp; right
      </p>
    </div>
  );
}
