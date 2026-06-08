"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link2, ArrowRight, Sparkles, Play } from "lucide-react";
import { LoadingSpinner } from "./LoadingSpinner";

interface URLInputFormProps {
  onSubmit: (urlA: string, urlB: string) => void;
  isLoading: boolean;
  currentStep?: string;
  progress?: number;
}

export function URLInputForm({ onSubmit, isLoading, currentStep, progress }: URLInputFormProps) {
  const [urlA, setUrlA] = useState("");
  const [urlB, setUrlB] = useState("");
  const [focused, setFocused] = useState<"A" | "B" | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!urlA.trim() || !urlB.trim()) return;
    onSubmit(urlA.trim(), urlB.trim());
  };

  const isValidYouTube = (url: string) => {
    return url.includes("youtube.com") || url.includes("youtu.be");
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className="w-full max-w-2xl mx-auto"
    >
      <div className="text-center mb-8">
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ delay: 0.2, type: "spring" }}
          className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-red-500/10 border border-red-500/20 text-red-400 text-sm font-medium mb-4"
        >
          <Play size={14} />
          <span>YouTube Only — AI-Powered Video Analysis</span>
        </motion.div>
        <h1 className="text-4xl md:text-5xl font-bold bg-gradient-to-r from-white via-red-200 to-orange-400 bg-clip-text text-transparent mb-3">
          Compare Two YouTube Videos
        </h1>
        <p className="text-slate-400 text-lg">
          Paste two YouTube URLs. Our AI analyzes why one performs better.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Video A Input */}
          <motion.div
            animate={{ scale: focused === "A" ? 1.02 : 1 }}
            className="relative group"
          >
            <div className="relative flex items-center gap-3 bg-slate-900/80 backdrop-blur-xl border border-slate-700/50 rounded-xl px-4 py-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-red-500/20 flex items-center justify-center">
                <Play size={16} className="text-red-400" />
              </div>
              <div className="flex-1">
                <label className="block text-xs text-slate-500 font-medium mb-1">
                  YouTube Video A URL
                </label>
                <input
                  type="url"
                  value={urlA}
                  onChange={(e) => setUrlA(e.target.value)}
                  onFocus={() => setFocused("A")}
                  onBlur={() => setFocused(null)}
                  placeholder="https://youtube.com/watch?v=..."
                  className="w-full bg-transparent text-white placeholder-slate-600 outline-none text-sm"
                  required
                />
              </div>
              <Link2 size={16} className="text-slate-600" />
            </div>
            {urlA && !isValidYouTube(urlA) && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="text-red-400 text-xs mt-1 ml-2"
              >
                Please enter a valid YouTube URL
              </motion.p>
            )}
          </motion.div>

          {/* Video B Input */}
          <motion.div
            animate={{ scale: focused === "B" ? 1.02 : 1 }}
            className="relative group"
          >
            <div className="relative flex items-center gap-3 bg-slate-900/80 backdrop-blur-xl border border-slate-700/50 rounded-xl px-4 py-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-red-500/20 flex items-center justify-center">
                <Play size={16} className="text-red-400" />
              </div>
              <div className="flex-1">
                <label className="block text-xs text-slate-500 font-medium mb-1">
                  YouTube Video B URL
                </label>
                <input
                  type="url"
                  value={urlB}
                  onChange={(e) => setUrlB(e.target.value)}
                  onFocus={() => setFocused("B")}
                  onBlur={() => setFocused(null)}
                  placeholder="https://youtube.com/watch?v=..."
                  className="w-full bg-transparent text-white placeholder-slate-600 outline-none text-sm"
                  required
                />
              </div>
              <Link2 size={16} className="text-slate-600" />
            </div>
            {urlB && !isValidYouTube(urlB) && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="text-red-400 text-xs mt-1 ml-2"
              >
                Please enter a valid YouTube URL
              </motion.p>
            )}
          </motion.div>
        </div>

        <motion.button
          type="submit"
          disabled={isLoading || !urlA || !urlB || !isValidYouTube(urlA) || !isValidYouTube(urlB)}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="w-full relative group overflow-hidden rounded-xl bg-gradient-to-r from-red-500 to-orange-600 text-white font-semibold py-4 px-6 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
        >
          <div className="absolute inset-0 bg-gradient-to-r from-orange-600 to-red-500 opacity-0 group-hover:opacity-100 transition-opacity" />
          <div className="relative flex items-center justify-center gap-2">
            {isLoading ? (
              <>
                <LoadingSpinner size={20} />
                <span>Analyzing...</span>
              </>
            ) : (
              <>
                <span>Start Analysis</span>
                <ArrowRight size={18} />
              </>
            )}
          </div>
        </motion.button>
      </form>

      {/* Real-time Processing Animation */}
      <AnimatePresence>
        {isLoading && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="mt-8 max-w-2xl mx-auto"
          >
            <div className="flex items-center justify-between mb-3 text-sm">
              <span className="text-slate-400">{currentStep || "Processing..."}</span>
              <span className="text-red-400 font-medium">{progress || 0}%</span>
            </div>
            
            <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden relative">
              <motion.div
                className="h-full bg-gradient-to-r from-red-400 to-orange-500 rounded-full"
                initial={{ width: 0 }}
                animate={{ width: `${progress || 0}%` }}
                transition={{ duration: 0.5, ease: "easeOut" }}
              />
              {/* Shimmer effect */}
              <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent animate-shimmer" />
            </div>

            {/* Processing Steps */}
            <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-2">
              {[
                { label: "Metadata", icon: "📊", active: (progress || 0) >= 10 },
                { label: "Comments", icon: "💬", active: (progress || 0) >= 25 },
                { label: "Transcript", icon: "📝", active: (progress || 0) >= 50 },
                { label: "Embedding", icon: "🧠", active: (progress || 0) >= 75 },
              ].map((step, i) => (
                <motion.div
                  key={step.label}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ 
                    opacity: step.active ? 1 : 0.3,
                    scale: step.active ? 1 : 0.9,
                  }}
                  transition={{ delay: i * 0.1 }}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium ${
                    step.active 
                      ? "bg-red-500/10 border border-red-500/20 text-red-400" 
                      : "bg-slate-800/50 border border-slate-700/30 text-slate-600"
                  }`}
                >
                  <span>{step.icon}</span>
                  <span>{step.label}</span>
                  {step.active && (
                    <motion.div
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                      className="w-3 h-3 border-2 border-red-400 border-t-transparent rounded-full ml-auto"
                    />
                  )}
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}