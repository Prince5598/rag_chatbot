"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X, ExternalLink, Clock } from "lucide-react";
import { Citation } from "@/types";

interface CitationSidebarProps {
  citations: Citation[];
  onClose: () => void;
}

export function CitationSidebar({ citations, onClose }: CitationSidebarProps) {
  if (citations.length === 0) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, x: 100 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: 100 }}
        transition={{ type: "spring", damping: 25, stiffness: 200 }}
        className="fixed right-4 top-20 w-80 max-h-[70vh] bg-slate-900/95 backdrop-blur-xl border border-slate-700/50 rounded-2xl shadow-2xl z-50 overflow-hidden"
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-700/50">
          <div className="text-white font-semibold text-sm">Sources</div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-500 hover:text-white hover:bg-slate-700/50 transition"
          >
            <X size={16} />
          </button>
        </div>

        <div className="overflow-y-auto p-3 space-y-2 max-h-[60vh]">
          {citations.map((cite, i) => (
            <motion.div
              key={`${cite.video_id}-${cite.chunk_index}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className={`p-3 rounded-xl border ${
                cite.video_id === "A"
                  ? "bg-cyan-500/5 border-cyan-500/20"
                  : "bg-purple-500/5 border-purple-500/20"
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-1.5">
                  <span
                    className={`text-xs font-bold px-1.5 py-0.5 rounded ${
                      cite.video_id === "A"
                        ? "bg-cyan-500/20 text-cyan-400"
                        : "bg-purple-500/20 text-purple-400"
                    }`}
                  >
                    {cite.video_id}-{cite.chunk_index}
                  </span>
                  <div className="flex items-center gap-1 text-slate-500 text-xs">
                    <Clock size={10} />
                    {cite.start_time.toFixed(1)}s - {cite.end_time.toFixed(1)}s
                  </div>
                </div>
                <button
                  onClick={() => {
                    const el = document.getElementById(`video-${cite.video_id}`);
                    el?.scrollIntoView({ behavior: "smooth", block: "center" });
                  }}
                  className="text-slate-500 hover:text-white transition"
                >
                  <ExternalLink size={12} />
                </button>
              </div>
              <p className="text-slate-300 text-xs leading-relaxed line-clamp-3">{cite.text}</p>
              {cite.rerank_score && (
                <div className="mt-1.5 text-[10px] text-slate-600">
                  Relevance: {(cite.rerank_score * 100).toFixed(1)}%
                </div>
              )}
            </motion.div>
          ))}
        </div>
      </motion.div>
    </AnimatePresence>
  );
}