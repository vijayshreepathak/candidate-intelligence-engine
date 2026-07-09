"use client";

import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Info } from "lucide-react";
import { cn } from "@/lib/utils";

export function InfoTip({
  text,
  title,
  features,
  className,
}: {
  text: string;
  title?: string;
  features?: string[];
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);

  return (
    <span
      ref={ref}
      className={cn("relative inline-flex", className)}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <span
        role="button"
        tabIndex={0}
        className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-[#ffd54a]/40 bg-[#ffd54a]/10 text-[#ffd54a] hover:bg-[#ffd54a]/20 transition-colors cursor-pointer"
        aria-label="More info"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.stopPropagation()}
      >
        <Info size={10} />
      </span>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 4, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 4, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute left-1/2 -translate-x-1/2 top-full z-50 mt-2 w-64 rounded-lg border border-[#ffd54a]/30 bg-[#0f1117] p-3 shadow-xl shadow-black/50"
          >
            <div className="absolute -top-1.5 left-1/2 h-3 w-3 -translate-x-1/2 rotate-45 border-l border-t border-[#ffd54a]/30 bg-[#0f1117]" />
            {title && <p className="text-xs font-semibold text-[#ffd54a] mb-1">{title}</p>}
            <p className="text-xs text-[#8b919a] leading-relaxed">{text}</p>
            {features && features.length > 0 && (
              <ul className="mt-2 space-y-1 border-t border-[#23262d] pt-2">
                {features.map((f) => (
                  <li key={f} className="flex items-start gap-1.5 text-[10px] text-[#8b919a]">
                    <span className="text-[#00ff88] mt-0.5">•</span>{f}
                  </li>
                ))}
              </ul>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </span>
  );
}
