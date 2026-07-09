"use client";

import { useEffect, useState } from "react";
import { Sidebar } from "./Sidebar";
import { api } from "@/lib/api";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [apiStatus, setApiStatus] = useState<"ok" | "down">("down");

  useEffect(() => {
    const check = () => api.health().then(() => setApiStatus("ok")).catch(() => setApiStatus("down"));
    check();
    const interval = setInterval(check, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="flex min-h-screen bg-[#050505]">
      <Sidebar apiStatus={apiStatus} />
      <main className="flex-1 overflow-auto">
        <div className="mx-auto max-w-7xl px-8 py-8">{children}</div>
      </main>
    </div>
  );
}
