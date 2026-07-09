"use client";

import { useMemo } from "react";
import { AlertTriangle } from "lucide-react";
import { Card, CardHeader, Badge, ConfidenceBar } from "./design-system";
import {
  CATEGORY_ORDER,
  formatSourceLabel,
  groupSkillsByCategory,
  agreementBarWidth,
} from "@/lib/skill-merge";
import type { MergeDecision, SkillDetail } from "@/lib/api";

function AgreementBar({ agreement, total }: { agreement: number; total: number }) {
  const width = agreementBarWidth(agreement, total);
  const blocks = Math.min(5, total);
  const filled = total > 0 ? Math.round((agreement / total) * blocks) : 0;
  return (
    <div className="flex items-center gap-2">
      <div className="flex gap-0.5">
        {Array.from({ length: blocks }).map((_, i) => (
          <div
            key={i}
            className={`h-2 w-3 rounded-sm ${i < filled ? "bg-[#00ff88]" : "bg-[#23262d]"}`}
          />
        ))}
      </div>
      <span className="text-[10px] tabular-nums text-[#8b919a]">
        {agreement}/{total} Sources
      </span>
      <div className="h-1 flex-1 min-w-[40px] rounded-full bg-[#23262d] hidden sm:block">
        <div className="h-full rounded-full bg-[#00ff88]" style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}

function SkillRow({ skill, totalSources }: { skill: SkillDetail; totalSources: number }) {
  const total = skill.total_sources ?? totalSources;
  const agreement = skill.agreement_count ?? skill.contributing_sources?.length ?? 0;

  return (
    <div className="rounded-md border border-[#23262d] bg-[#050505] p-3 space-y-2">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-white">{skill.canonical_name}</p>
          {skill.low_confidence && (
            <p className="text-xs text-[#ffd54a] flex items-center gap-1 mt-1">
              <AlertTriangle size={12} /> Low Confidence
              {skill.low_confidence_reason && (
                <span className="text-[#8b919a]"> — {skill.low_confidence_reason}</span>
              )}
            </p>
          )}
        </div>
        <ConfidenceBar
          value={skill.confidence ?? 0}
          label="Per Skill Confidence"
          breakdown={skill.confidence_breakdown}
          compact
        />
      </div>

      <div>
        <p className="text-[10px] uppercase text-[#5c6370] mb-1">Contributing Sources</p>
        <div className="flex flex-wrap gap-1">
          {(skill.contributing_sources ?? []).map((src) => (
            <Badge key={src} variant="muted">{formatSourceLabel(src)}</Badge>
          ))}
        </div>
      </div>

      <AgreementBar agreement={agreement} total={total} />

      {skill.normalization_history && skill.normalization_history.length > 0 && (
        <div>
          <p className="text-[10px] uppercase text-[#5c6370] mb-1">Normalization</p>
          <div className="space-y-0.5">
            {skill.normalization_history.map((step) => (
              <p key={step} className="text-xs font-mono text-[#8b919a]">{step}</p>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export function SkillsMergePanel({ decision }: { decision: MergeDecision }) {
  const summary = decision.merge_summary;
  const skills = decision.skill_details ?? [];
  const grouped = useMemo(() => groupSkillsByCategory(skills), [skills]);
  const totalSources = summary?.unique_sources ?? 5;

  if (!decision || decision.field !== "skills") return null;

  return (
    <Card>
      <CardHeader
        title="Skills Union Merge"
        subtitle="Union merge — all validated skills included (no winner/loser)"
      />

      {summary && (
        <div className="px-5 py-4 border-b border-[#23262d] grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <div>
            <p className="text-[#5c6370] uppercase text-[10px]">Extracted</p>
            <p className="text-white font-medium">{summary.extracted}</p>
          </div>
          <div>
            <p className="text-[#5c6370] uppercase text-[10px]">Aliases Normalized</p>
            <p className="text-white font-medium">{summary.aliases_normalized}</p>
          </div>
          <div>
            <p className="text-[#5c6370] uppercase text-[10px]">Duplicates Removed</p>
            <p className="text-white font-medium">{summary.duplicates_removed}</p>
          </div>
          <div>
            <p className="text-[#5c6370] uppercase text-[10px]">Canonical Retained</p>
            <p className="text-[#00ff88] font-medium">{summary.canonical_retained}</p>
          </div>
          <div className="col-span-2 md:col-span-4 pt-2 border-t border-[#23262d]/50 grid grid-cols-3 gap-3">
            <div>
              <p className="text-[#5c6370] uppercase text-[10px]">Overall Skill Confidence</p>
              <ConfidenceBar
                value={summary.overall_skill_confidence ?? decision.confidence}
                breakdown={{
                  cross_source_agreement: summary.average_confidence,
                  reason: "Average across all canonical skills",
                }}
              />
            </div>
            <div>
              <p className="text-[#5c6370] uppercase text-[10px]">Highest</p>
              <p className="text-white">{((summary.highest_confidence ?? 0) * 100).toFixed(0)}%</p>
            </div>
            <div>
              <p className="text-[#5c6370] uppercase text-[10px]">Lowest</p>
              <p className="text-white">{((summary.lowest_confidence ?? 0) * 100).toFixed(0)}%</p>
            </div>
          </div>
        </div>
      )}

      <div className="p-5 space-y-6 max-h-[640px] overflow-auto">
        {CATEGORY_ORDER.map((category) => {
          const items = grouped.get(category);
          if (!items?.length) return null;
          return (
            <div key={category}>
              <h4 className="text-xs uppercase tracking-wider text-[#ffd54a] mb-3">{category}</h4>
              <div className="space-y-2">
                {items.map((skill) => (
                  <SkillRow key={skill.canonical_name} skill={skill} totalSources={totalSources} />
                ))}
              </div>
            </div>
          );
        })}
        {skills.length === 0 && (
          <p className="text-sm text-[#8b919a]">No skill details available for this merge.</p>
        )}
      </div>
    </Card>
  );
}
