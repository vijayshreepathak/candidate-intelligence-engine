"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import { Play, GitBranch, HelpCircle, Timer, Search, CheckCircle, ArrowLeftRight, Zap } from "lucide-react";
import { cn } from "@/lib/utils";
import { StatusChip } from "./design-system";

const NAV = [
  { href: "/", label: "Run Pipeline", icon: Play },
  { href: "/visualize", label: "Visualize", icon: GitBranch },
  { href: "/explain", label: "Explain", icon: HelpCircle },
  { href: "/benchmark", label: "Benchmark", icon: Timer },
  { href: "/inspect", label: "Inspect", icon: Search },
  { href: "/validate", label: "Validate", icon: CheckCircle },
  { href: "/diff", label: "Diff", icon: ArrowLeftRight },
];

export function Sidebar({ apiStatus }: { apiStatus?: "ok" | "down" }) {
  const pathname = usePathname();
  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-[#23262d] bg-[#050505]">
      <div className="border-b border-[#23262d] px-5 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#00ff88]/10 border border-[#00ff88]/20">
            <Zap size={16} className="text-[#00ff88]" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-white tracking-tight">CITE</h1>
            <p className="text-[10px] text-[#5c6370] uppercase tracking-widest">Transform Engine</p>
          </div>
        </div>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {NAV.map((item) => {
          const active = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link key={item.href} href={item.href}>
              <motion.div whileHover={{ x: 2 }} className={cn("flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors", active ? "bg-[#00ff88]/8 text-[#00ff88]" : "text-[#8b919a] hover:bg-[#0f1117] hover:text-white")}>
                <Icon size={16} strokeWidth={active ? 2.5 : 2} />
                <span className="flex-1 font-medium">{item.label}</span>
              </motion.div>
            </Link>
          );
        })}
      </nav>
      <div className="border-t border-[#23262d] px-5 py-4">
        <div className="flex items-center justify-between">
          <span className="text-xs text-[#5c6370]">API</span>
          <StatusChip status={apiStatus === "ok" ? "ok" : "error"} />
        </div>
      </div>
    </aside>
  );
}
