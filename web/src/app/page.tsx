"use client";

import { Suspense } from "react";
import { useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { WorkflowProvider, useWorkflow, WorkflowStep } from "@/components/workflow-context";
import { WorkflowShell } from "@/components/workflow-shell";
import {
  SourcesStep, ExtractionStep, MergeStep, ExplainStep, ValidateStep, ExportStep,
} from "@/components/workflow-steps";

const VALID_STEPS: WorkflowStep[] = ["sources", "extraction", "merge", "explain", "validate", "export"];

function WorkflowContent() {
  const { step, setStep } = useWorkflow();
  const searchParams = useSearchParams();

  useEffect(() => {
    const s = searchParams.get("step") as WorkflowStep | null;
    if (s && VALID_STEPS.includes(s)) setStep(s);
  }, [searchParams, setStep]);

  switch (step) {
    case "sources": return <SourcesStep />;
    case "extraction": return <ExtractionStep />;
    case "merge": return <MergeStep />;
    case "explain": return <ExplainStep />;
    case "validate": return <ValidateStep />;
    case "export": return <ExportStep />;
    default: return <SourcesStep />;
  }
}

function WorkflowApp() {
  return (
    <WorkflowProvider>
      <WorkflowShell>
        <WorkflowContent />
      </WorkflowShell>
    </WorkflowProvider>
  );
}

export default function WorkflowPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#050505] flex items-center justify-center text-[#8b919a]">Loading...</div>}>
      <WorkflowApp />
    </Suspense>
  );
}
