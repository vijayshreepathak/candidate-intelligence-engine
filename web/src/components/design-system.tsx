"use client";

import React from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export function PageHeader({
  title,
  description,
  action,
  badge,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
  badge?: React.ReactNode;
}) {
  return (
    <div className="sticky top-0 z-20 -mx-8 -mt-8 mb-8 flex items-start justify-between border-b border-[#23262d] bg-[#050505]/90 px-8 py-6 backdrop-blur-md">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-xl font-semibold tracking-tight text-white">{title}</h1>
          {badge}
        </div>
        {description && <p className="mt-1 text-sm text-[#8b919a]">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Card({
  children,
  className,
  hover = false,
}: {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
}) {
  return (
    <motion.div
      whileHover={hover ? { borderColor: "#3a3f4b" } : undefined}
      className={cn("rounded-lg border border-[#23262d] bg-[#0f1117]", className)}
    >
      {children}
    </motion.div>
  );
}

export function CardHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex items-center justify-between border-b border-[#23262d] px-5 py-4">
      <div>
        <h3 className="text-sm font-medium text-white">{title}</h3>
        {subtitle && <p className="text-xs text-[#8b919a] mt-0.5">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function Badge({
  children,
  variant = "default",
}: {
  children: React.ReactNode;
  variant?: "default" | "success" | "warning" | "error" | "muted";
}) {
  const styles = {
    default: "bg-[#23262d] text-[#8b919a]",
    success: "bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/20",
    warning: "bg-[#ffd54a]/10 text-[#ffd54a] border border-[#ffd54a]/20",
    error: "bg-[#ff4d6a]/10 text-[#ff4d6a] border border-[#ff4d6a]/20",
    muted: "bg-[#0f1117] text-[#5c6370] border border-[#23262d]",
  };
  return (
    <span className={cn("inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium", styles[variant])}>
      {children}
    </span>
  );
}

export function StatusChip({ status }: { status: "ok" | "warn" | "error" | "idle" }) {
  const map = {
    ok: { label: "Healthy", color: "bg-[#00ff88]", text: "text-[#00ff88]" },
    warn: { label: "Warning", color: "bg-[#ffd54a]", text: "text-[#ffd54a]" },
    error: { label: "Offline", color: "bg-[#ff4d6a]", text: "text-[#ff4d6a]" },
    idle: { label: "Idle", color: "bg-[#5c6370]", text: "text-[#8b919a]" },
  };
  const s = map[status];
  return (
    <span className={cn("inline-flex items-center gap-2 text-xs font-medium", s.text)}>
      <span className={cn("h-2 w-2 rounded-full", s.color, status === "ok" && "pulse-live")} />
      {s.label}
    </span>
  );
}

export function MetricCard({
  label,
  value,
  sub,
  trend,
  title,
}: {
  label: string;
  value: string | number;
  sub?: string;
  trend?: "up" | "down" | "neutral";
  title?: string;
}) {
  const display = String(value);
  return (
    <Card className="p-5 min-w-0 overflow-hidden">
      <p className="text-xs font-medium uppercase tracking-wider text-[#5c6370]">{label}</p>
      <p
        className="mt-2 text-2xl font-semibold tabular-nums text-white truncate"
        title={title ?? (display.length > 20 ? display : undefined)}
      >
        {value}
      </p>
      {sub && (
        <p className={cn("mt-1 text-xs", trend === "up" ? "text-[#00ff88]" : trend === "down" ? "text-[#ff4d6a]" : "text-[#8b919a]")}>
          {sub}
        </p>
      )}
    </Card>
  );
}

export function ConfidenceBar({
  value,
  showLabel = true,
  label,
  breakdown,
  compact = false,
}: {
  value: number;
  showLabel?: boolean;
  label?: string;
  compact?: boolean;
  breakdown?: {
    cross_source_agreement?: number;
    validation_score?: number;
    normalization_success?: boolean;
    reason?: string;
  };
}) {
  const pct = Math.min(100, Math.max(0, value * 100));
  const color = pct >= 80 ? "#00ff88" : pct >= 50 ? "#ffd54a" : "#ff4d6a";
  const tooltip = breakdown
    ? [
        breakdown.reason,
        breakdown.cross_source_agreement != null
          ? `Cross Source Agreement: ${(breakdown.cross_source_agreement * 100).toFixed(0)}%`
          : null,
        breakdown.validation_score != null
          ? `Validation Score: ${(breakdown.validation_score * 100).toFixed(0)}%`
          : null,
        breakdown.normalization_success != null
          ? `Normalization Success: ${breakdown.normalization_success ? "Yes" : "No"}`
          : null,
        "Final = source weight × extraction confidence × agreement factors",
      ]
        .filter(Boolean)
        .join("\n")
    : undefined;

  return (
    <div className={compact ? "min-w-[120px]" : undefined} title={tooltip}>
      {label && <p className="text-[10px] uppercase text-[#5c6370] mb-1">{label}</p>}
      <div className="flex items-center gap-3">
        <div className={`${compact ? "h-1" : "h-1.5"} flex-1 overflow-hidden rounded-full bg-[#23262d]`}>
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${pct}%` }}
            transition={{ duration: 0.6, ease: "easeOut" }}
            className="h-full rounded-full"
            style={{ backgroundColor: color }}
          />
        </div>
        {showLabel && (
          <span className={`${compact ? "w-8 text-[10px]" : "w-10 text-xs"} text-right tabular-nums text-[#8b919a]`}>
            {pct.toFixed(0)}%
          </span>
        )}
      </div>
    </div>
  );
}

export function Button({
  children,
  onClick,
  disabled,
  variant = "primary",
  size = "md",
  className,
}: {
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "primary" | "secondary" | "ghost";
  size?: "sm" | "md";
  className?: string;
}) {
  const variants = {
    primary: "bg-[#00ff88] text-[#050505] hover:bg-[#00ff88]/90 font-medium",
    secondary: "bg-[#23262d] text-white hover:bg-[#2d3139] border border-[#23262d]",
    ghost: "text-[#8b919a] hover:text-white hover:bg-[#23262d]",
  };
  const sizes = { sm: "px-3 py-1.5 text-xs", md: "px-4 py-2 text-sm" };
  return (
    <motion.button
      whileTap={{ scale: 0.98 }}
      onClick={onClick}
      disabled={disabled}
      className={cn("inline-flex items-center justify-center gap-2 rounded-md transition-colors disabled:opacity-40 disabled:cursor-not-allowed", variants[variant], sizes[size], className)}
    >
      {children}
    </motion.button>
  );
}

export function Select({
  label,
  value,
  onChange,
  options,
  placeholder,
  disabled,
}: {
  label?: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
  placeholder?: string;
  disabled?: boolean;
}) {
  return (
    <div>
      {label && <label className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-[#5c6370]">{label}</label>}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled || options.length === 0}
        className="w-full appearance-none rounded-md border border-[#23262d] bg-[#0f1117] px-3 py-2.5 text-sm text-white outline-none transition-colors hover:border-[#3a3f4b] focus:border-[#00ff88]/50 focus:ring-1 focus:ring-[#00ff88]/20 disabled:opacity-50"
      >
        {placeholder && !value && <option value="" disabled>{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton rounded-md", className)} />;
}

export function EmptyState({ title, description, action }: { title: string; description?: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg border border-[#23262d] bg-[#0f1117]">
        <span className="text-xl text-[#5c6370]">∅</span>
      </div>
      <p className="text-sm font-medium text-white">{title}</p>
      {description && <p className="mt-1 max-w-sm text-xs text-[#8b919a]">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="rounded-lg border border-[#ff4d6a]/30 bg-[#ff4d6a]/5 px-4 py-3 text-sm text-[#ff4d6a]">
      {message}
    </motion.div>
  );
}

export function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = React.useState(false);
  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={async () => {
        const { copyToClipboard } = await import("@/lib/utils");
        if (await copyToClipboard(text)) {
          setCopied(true);
          setTimeout(() => setCopied(false), 2000);
        }
      }}
    >
      {copied ? "Copied" : "Copy"}
    </Button>
  );
}

export function Tabs({ tabs, active, onChange }: { tabs: { id: string; label: string }[]; active: string; onChange: (id: string) => void }) {
  return (
    <div className="flex gap-1 border-b border-[#23262d]">
      {tabs.map((tab) => (
        <button key={tab.id} onClick={() => onChange(tab.id)} className={cn("relative px-4 py-2.5 text-sm font-medium transition-colors", active === tab.id ? "text-white" : "text-[#8b919a] hover:text-white")}>
          {tab.label}
          {active === tab.id && <motion.div layoutId="tab-indicator" className="absolute bottom-0 left-0 right-0 h-0.5 bg-[#00ff88]" />}
        </button>
      ))}
    </div>
  );
}

export function ProgressBar({ value, max = 100 }: { value: number; max?: number }) {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div className="h-1 overflow-hidden rounded-full bg-[#23262d]">
      <motion.div initial={{ width: 0 }} animate={{ width: `${pct}%` }} className="h-full rounded-full bg-[#00ff88]" />
    </div>
  );
}
