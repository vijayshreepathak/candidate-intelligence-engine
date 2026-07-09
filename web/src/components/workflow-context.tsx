"use client";

import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from "react";
import { api, RunResponse } from "@/lib/api";

export type WorkflowStep = "sources" | "extraction" | "merge" | "explain" | "validate" | "export";

interface WorkflowState {
  step: WorkflowStep;
  setStep: (s: WorkflowStep) => void;
  config: string;
  setConfig: (c: string) => void;
  selectedInputs: string[];
  setSelectedInputs: (i: string[]) => void;
  configs: { name: string }[];
  inputs: { name: string; connector: string; source_type: string }[];
  result: RunResponse | null;
  setResult: (r: RunResponse | null) => void;
  apiOk: boolean;
  apiError: string;
  refreshData: () => Promise<void>;
  loading: boolean;
}

const WorkflowContext = createContext<WorkflowState | null>(null);

export function WorkflowProvider({ children }: { children: ReactNode }) {
  const [step, setStep] = useState<WorkflowStep>("sources");
  const [config, setConfig] = useState("default.json");
  const [selectedInputs, setSelectedInputs] = useState<string[]>([]);
  const [configs, setConfigs] = useState<{ name: string }[]>([]);
  const [inputs, setInputs] = useState<{ name: string; connector: string; source_type: string }[]>([]);
  const [result, setResult] = useState<RunResponse | null>(null);
  const [apiOk, setApiOk] = useState(false);
  const [apiError, setApiError] = useState("");
  const [loading, setLoading] = useState(true);

  const refreshData = useCallback(async () => {
    setLoading(true);
    setApiError("");
    try {
      await api.health();
      setApiOk(true);
      const [cfgList, inputList] = await Promise.all([api.listConfigs(), api.listInputs()]);
      setConfigs(cfgList);
      setInputs(inputList);
      setSelectedInputs((prev) => (prev.length === 0 && inputList.length ? inputList.map((x) => x.name) : prev));
    } catch (e) {
      setApiOk(false);
      setApiError(e instanceof Error ? e.message : "API unavailable — run: .\\scripts\\run.ps1 -Command api");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshData();
    const interval = setInterval(() => {
      api.health().then(() => setApiOk(true)).catch(() => setApiOk(false));
    }, 10000);
    return () => clearInterval(interval);
  }, [refreshData]);

  return (
    <WorkflowContext.Provider
      value={{
        step, setStep, config, setConfig, selectedInputs, setSelectedInputs,
        configs, inputs, result, setResult, apiOk, apiError, refreshData, loading,
      }}
    >
      {children}
    </WorkflowContext.Provider>
  );
}

export function useWorkflow() {
  const ctx = useContext(WorkflowContext);
  if (!ctx) throw new Error("useWorkflow must be used within WorkflowProvider");
  return ctx;
}
