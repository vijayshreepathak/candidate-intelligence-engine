"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X, Zap, GitBranch, Shield, FileOutput, Database, Merge } from "lucide-react";
import { Button } from "./design-system";

const FEATURES = [
  {
    icon: Database,
    title: "Multi-Source Ingestion",
    desc: "Ingest ATS JSON, Recruiter CSV, GitHub API, Resume PDF, and Recruiter Notes through pluggable connectors.",
    color: "#00ff88",
  },
  {
    icon: Merge,
    title: "Policy-Driven Merge",
    desc: "Configurable merge strategies per field — union, highest confidence, timeline merge — with explainable decisions.",
    color: "#ffd54a",
  },
  {
    icon: GitBranch,
    title: "Full Provenance",
    desc: "Every output field traces back to its source with a complete transformation chain for audit compliance.",
    color: "#00ff88",
  },
  {
    icon: Shield,
    title: "Schema Validation",
    desc: "Runtime projection configs validated against JSON schema. Missing fields handled gracefully.",
    color: "#ffd54a",
  },
  {
    icon: FileOutput,
    title: "Deterministic Export",
    desc: "Same inputs always produce identical JSON. E.164 phones, canonical skills, confidence scores.",
    color: "#00ff88",
  },
  {
    icon: Zap,
    title: "Sub-50ms Pipeline",
    desc: "Parallel source extraction, normalization caching, union-find identity resolution.",
    color: "#ffd54a",
  },
];

export function FeaturesModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm"
            onClick={onClose}
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            className="fixed left-1/2 top-1/2 z-50 w-full max-w-2xl -translate-x-1/2 -translate-y-1/2 rounded-xl border border-[#23262d] bg-[#0f1117] p-6 shadow-2xl"
          >
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-lg font-semibold text-white">Platform Features</h2>
                <p className="text-sm text-[#8b919a]">Candidate Intelligence Transformation Engine</p>
              </div>
              <button onClick={onClose} className="text-[#8b919a] hover:text-white"><X size={20} /></button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-h-[60vh] overflow-y-auto">
              {FEATURES.map((f) => (
                <div key={f.title} className="rounded-lg border border-[#23262d] bg-[#050505] p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <f.icon size={16} style={{ color: f.color }} />
                    <h3 className="text-sm font-medium text-white">{f.title}</h3>
                  </div>
                  <p className="text-xs text-[#8b919a] leading-relaxed">{f.desc}</p>
                </div>
              ))}
            </div>
            <div className="mt-6 flex justify-end">
              <Button onClick={onClose}>Got it</Button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

const WORKFLOW_INFO = `This platform transforms heterogeneous candidate data from multiple sources into unified, explainable JSON profiles.

Workflow: Select sources → Extract & inspect → Visualize merge → Explain field decisions → Validate config → Export output.

Each step builds on the previous. Run the pipeline in Sources to populate data for later steps.`;

export function InfoModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm" onClick={onClose} />
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="fixed left-1/2 top-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-xl border border-[#23262d] bg-[#0f1117] p-6 shadow-2xl"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">How It Works</h2>
              <button onClick={onClose} className="text-[#8b919a] hover:text-white"><X size={20} /></button>
            </div>
            <p className="text-sm text-[#8b919a] leading-relaxed whitespace-pre-line">{WORKFLOW_INFO}</p>
            <div className="mt-4 rounded-lg border border-[#ffd54a]/20 bg-[#ffd54a]/5 p-3">
              <p className="text-xs text-[#ffd54a] font-medium">Tip: Hover the (i) icons throughout the UI for contextual help on each feature.</p>
            </div>
            <div className="mt-4 flex justify-end"><Button onClick={onClose}>Close</Button></div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
