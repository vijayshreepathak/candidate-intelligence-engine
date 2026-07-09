/** Helpers for union merge visualization and skill grouping. */

import type { MergeDecision, SkillDetail } from "@/lib/api";

export const UNION_STRATEGIES = new Set(["union", "merge_timeline", "merge_institutions"]);

export function isUnionStrategy(strategy: string): boolean {
  return UNION_STRATEGIES.has(strategy.toLowerCase());
}

export const CATEGORY_ORDER = [
  "Languages",
  "Frameworks",
  "Cloud",
  "Databases",
  "Messaging",
  "DevOps",
  "Practices",
  "ML",
  "Other",
];

export function groupSkillsByCategory(skills: SkillDetail[]): Map<string, SkillDetail[]> {
  const groups = new Map<string, SkillDetail[]>();
  for (const skill of skills) {
    const cat = skill.category || "Other";
    if (!groups.has(cat)) groups.set(cat, []);
    groups.get(cat)!.push(skill);
  }
  for (const [, list] of groups) {
    list.sort((a, b) => (b.confidence ?? 0) - (a.confidence ?? 0));
  }
  return groups;
}

export function formatSourceLabel(source: string): string {
  return source
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export type IncomingStatus = "included" | "merged" | "duplicate" | "filtered";

export function resolveIncomingStatus(
  candidate: { status?: string },
  isUnion: boolean,
): IncomingStatus {
  if (!isUnion) return "included";
  const status = (candidate.status || "included").toLowerCase();
  if (status === "duplicate") return "duplicate";
  if (status === "filtered") return "filtered";
  if (status === "merged") return "merged";
  return "included";
}

export function incomingStatusLabel(status: IncomingStatus): string {
  switch (status) {
    case "included":
      return "✓ Included";
    case "merged":
      return "Merged";
    case "duplicate":
      return "Duplicate";
    case "filtered":
      return "Filtered";
    default:
      return status;
  }
}

export function findSkillsDecision(decisions: MergeDecision[]): MergeDecision | undefined {
  return decisions.find((d) => d.field === "skills");
}

export function agreementBarWidth(agreement: number, total: number): number {
  if (total <= 0) return 0;
  return Math.min(100, Math.max(0, (agreement / total) * 100));
}
