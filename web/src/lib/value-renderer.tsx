"use client";

import { cn } from "@/lib/utils";

/** Render nested values without [object Object] or unsafe truncation. */
export function formatDisplayValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) {
    if (value.length === 0) return "—";
    return value.map((v) => formatDisplayValue(v)).join(", ");
  }
  if (typeof value === "object") {
    const obj = value as Record<string, unknown>;
    if ("city" in obj || "region" in obj || "country_code" in obj) {
      const parts = [
        obj.city ? `City: ${obj.city}` : null,
        obj.region ? `Region: ${obj.region}` : null,
        obj.country_code ? `Country: ${obj.country_code}` : null,
      ].filter(Boolean);
      return parts.join(" · ") || JSON.stringify(obj);
    }
    if ("github" in obj || "linkedin" in obj || "portfolio" in obj) {
      const parts = [
        obj.github ? `GitHub: ${obj.github}` : null,
        obj.linkedin ? `LinkedIn: ${obj.linkedin}` : null,
        obj.portfolio ? `Portfolio: ${obj.portfolio}` : null,
      ].filter(Boolean);
      return parts.join(" · ") || JSON.stringify(obj);
    }
    return JSON.stringify(obj, null, 0);
  }
  return String(value);
}

export function ValueDisplay({
  value,
  className,
  mono = true,
}: {
  value: unknown;
  className?: string;
  mono?: boolean;
}) {
  const text = formatDisplayValue(value);

  if (typeof value === "object" && value !== null && !Array.isArray(value)) {
    const obj = value as Record<string, unknown>;
    if ("city" in obj || "region" in obj || "country_code" in obj) {
      return (
        <div className={cn("space-y-0.5 text-xs", className)}>
          {obj.city != null && <div><span className="text-[#5c6370]">City</span> <span className="text-white">{String(obj.city)}</span></div>}
          {obj.region != null && <div><span className="text-[#5c6370]">Region</span> <span className="text-white">{String(obj.region)}</span></div>}
          {obj.country_code != null && <div><span className="text-[#5c6370]">Country Code</span> <span className="text-white">{String(obj.country_code)}</span></div>}
          {obj.raw != null && <div className="text-[#5c6370] truncate max-w-full" title={String(obj.raw)}>Raw: {String(obj.raw)}</div>}
        </div>
      );
    }
    if ("github" in obj || "linkedin" in obj || "portfolio" in obj) {
      return (
        <div className={cn("space-y-0.5 text-xs", className)}>
          {obj.github != null && <div><span className="text-[#5c6370]">GitHub</span> <span className="text-white break-all">{String(obj.github)}</span></div>}
          {obj.linkedin != null && <div><span className="text-[#5c6370]">LinkedIn</span> <span className="text-white break-all">{String(obj.linkedin)}</span></div>}
          {obj.portfolio != null && <div><span className="text-[#5c6370]">Portfolio</span> <span className="text-white break-all">{String(obj.portfolio)}</span></div>}
        </div>
      );
    }
  }

  return (
    <span
      className={cn(mono && "font-mono", "break-words", className)}
      title={text.length > 60 ? text : undefined}
    >
      {text}
    </span>
  );
}

export function TruncatedValue({
  value,
  maxWidthClass = "max-w-md",
}: {
  value: unknown;
  maxWidthClass?: string;
}) {
  const text = formatDisplayValue(value);
  return (
    <span className={cn("inline-block truncate", maxWidthClass)} title={text}>
      {text}
    </span>
  );
}
