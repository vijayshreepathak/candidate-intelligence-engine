"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion } from "framer-motion";
import { Zap, Info, Sparkles, ChevronRight, Check } from "lucide-react";
import { cn } from "@/lib/utils";
import { StatusChip, Button } from "./design-system";
import { useWorkflow, WorkflowStep } from "./workflow-context";
import { InfoModal, FeaturesModal } from "./features-modal";

const STEPS: { id: WorkflowStep; label: string; short: string }[] = [
  { id: "sources", label: "Sources", short: "Select inputs & run" },
  { id: "extraction", label: "Extraction", short: "Inspect raw data" },
  { id: "merge", label: "Merge", short: "Visualize DAG" },
  { id: "explain", label: "Explain", short: "Provenance" },
  { id: "validate", label: "Validate", short: "Check config" },
  { id: "export", label: "Export", short: "Diff & download" },
];

const STEP_ORDER: WorkflowStep[] = STEPS.map((s) => s.id);

export function WorkflowShell({ children }: { children: React.ReactNode }) {
  const { step, setStep, apiOk, result } = useWorkflow();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [showInfo, setShowInfo] = useState(false);
  const [showFeatures, setShowFeatures] = useState(false);
  const currentIdx = STEP_ORDER.indexOf(step);

  const goToStep = (s: WorkflowStep) => {
    setStep(s);
    const params = new URLSearchParams(searchParams.toString());
    params.set("step", s);
    router.replace(`/?${params.toString()}`, { scroll: false });
  };

  const isStepComplete = (s: WorkflowStep): boolean => {
    if (s === "sources") return !!result;
    if (s === "extraction") return !!result;
    if (s === "merge") return !!result;
    if (s === "explain") return !!result;
    if (s === "validate") return !!result;
    if (s === "export") return !!result;
    return false;
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#050505]">
      {/* Top bar */}
      <header className="sticky top-0 z-40 border-b border-[#23262d] bg-[#050505]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-gradient-to-br from-[#00ff88]/20 to-[#ffd54a]/10 border border-[#00ff88]/30">
              <Zap size={16} className="text-[#00ff88]" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-white tracking-tight">CITE</h1>
              <p className="text-[9px] text-[#5c6370] uppercase tracking-widest">Transform Engine</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={() => setShowInfo(true)}>
              <Info size={14} className="text-[#ffd54a]" /> Info
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setShowFeatures(true)}>
              <Sparkles size={14} className="text-[#00ff88]" /> Features
            </Button>
            <StatusChip status={apiOk ? "ok" : "error"} />
          </div>
        </div>

        {/* Workflow stepper */}
        <div className="border-t border-[#23262d]/50 px-6 py-3 overflow-x-auto">
          <div className="mx-auto flex max-w-7xl items-center gap-1 min-w-max">
            {STEPS.map((s, i) => {
              const active = step === s.id;
              const done = isStepComplete(s.id) && !active;
              return (
                <div key={s.id} className="flex items-center">
                  <button
                    onClick={() => goToStep(s.id)}
                    className={cn(
                      "group flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition-all",
                      active
                        ? "bg-gradient-to-r from-[#00ff88]/15 to-[#ffd54a]/10 border border-[#00ff88]/40 text-white shadow-[0_0_12px_rgba(0,255,136,0.15)]"
                        : done
                          ? "text-[#00ff88] hover:bg-[#00ff88]/5"
                          : "text-[#8b919a] hover:text-white hover:bg-[#0f1117]"
                    )}
                  >
                    <span className={cn(
                      "flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold",
                      active ? "bg-[#00ff88] text-[#050505]" : done ? "bg-[#00ff88]/20 text-[#00ff88]" : "bg-[#23262d] text-[#8b919a]"
                    )}>
                      {done ? <Check size={12} /> : i + 1}
                    </span>
                    <div className="text-left hidden sm:block">
                      <p className="font-medium leading-none">{s.label}</p>
                      <p className="text-[10px] text-[#5c6370] mt-0.5">{s.short}</p>
                    </div>
                  </button>
                  {i < STEPS.length - 1 && (
                    <ChevronRight size={14} className="mx-1 text-[#23262d] shrink-0" />
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Progress bar */}
        <div className="h-0.5 bg-[#23262d]">
          <motion.div
            className="h-full bg-gradient-to-r from-[#00ff88] to-[#ffd54a]"
            animate={{ width: `${((currentIdx + 1) / STEPS.length) * 100}%` }}
            transition={{ duration: 0.4 }}
          />
        </div>
      </header>

      <main className="flex-1">
        <div className="mx-auto max-w-7xl px-6 py-6">{children}</div>
      </main>

      <InfoModal open={showInfo} onClose={() => setShowInfo(false)} />
      <FeaturesModal open={showFeatures} onClose={() => setShowFeatures(false)} />
    </div>
  );
}
