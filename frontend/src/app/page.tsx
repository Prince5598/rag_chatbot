"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { URLInputForm } from "@/components/URLInputForm";
import { VideoComparison } from "@/components/VideoComparison";
import { ChatPanel } from "@/components/ChatPanel";
import { ProgressBar } from "@/components/LoadingSpinner";
import { ingestVideos, getIngestStatus } from "@/lib/api";
import { VideoMetadata, IngestStatus } from "@/types";
import { Zap, AlertCircle } from "lucide-react";

export default function Home() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<IngestStatus | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId || status?.status === "complete" || status?.status === "error") return;

    const interval = setInterval(async () => {
      try {
        const s = await getIngestStatus(sessionId);
        setStatus(s);
        if (s.status === "complete" || s.status === "error") {
          clearInterval(interval);
        }
      } catch {
        clearInterval(interval);
      }
    }, 800); // Poll faster (800ms) for smoother animation

    return () => clearInterval(interval);
  }, [sessionId, status?.status]);

  const handleSubmit = async (urlA: string, urlB: string) => {
    setIsLoading(true);
    setError(null);
    setStatus(null);

    try {
      const res = await ingestVideos(urlA, urlB);
      setSessionId(res.session_id);
      setStatus({
        session_id: res.session_id,
        status: "processing",
        progress: 5,
        step: "Initializing...",
      });
    } catch (err: any) {
      setError(err.message || "Failed to start analysis");
    } finally {
      setIsLoading(false);
    }
  };

  const isComplete = status?.status === "complete";
  const videoA = status?.video_a;
  const videoB = status?.video_b;

  return (
    <main className="min-h-screen p-4 md:p-6 lg:p-8">
      <div className="max-w-7xl mx-auto">
        <AnimatePresence mode="wait">
          {!isComplete && (
            <motion.div
              key="input"
              exit={{ opacity: 0, y: -50 }}
              className="pt-10 md:pt-20"
            >
              <URLInputForm 
                onSubmit={handleSubmit} 
                isLoading={isLoading || (status?.status === "processing")}
                currentStep={status?.step}
                progress={status?.progress}
              />

              {error && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mt-6 max-w-2xl mx-auto flex items-center gap-2 px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm"
                >
                  <AlertCircle size={16} />
                  {error}
                </motion.div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        <AnimatePresence>
          {isComplete && videoA && videoB && (
            <motion.div
              key="analysis"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.6 }}
              className="space-y-6"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-500 to-orange-600 flex items-center justify-center">
                    <Zap size={20} className="text-white" />
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-white">Video Analysis</h2>
                    <p className="text-slate-500 text-sm">Session: {sessionId?.slice(0, 8)}...</p>
                  </div>
                </div>
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => {
                    setSessionId(null);
                    setStatus(null);
                  }}
                  className="px-4 py-2 rounded-lg bg-slate-800 border border-slate-700 text-slate-400 text-sm hover:text-white hover:border-slate-600 transition"
                >
                  New Analysis
                </motion.button>
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                <div className="space-y-6">
                  <VideoComparison videoA={videoA} videoB={videoB} />
                </div>
                <div className="h-[600px] xl:h-auto">
                  <ChatPanel sessionId={sessionId!} videoA={videoA} videoB={videoB} />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </main>
  );
}