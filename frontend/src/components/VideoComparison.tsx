"use client";

import { motion } from "framer-motion";
import { VideoMetadata } from "@/types";
import { VideoCard } from "./VideoCard";
import { ArrowRightLeft } from "lucide-react";

interface VideoComparisonProps {
  videoA: VideoMetadata;
  videoB: VideoMetadata;
}

export function VideoComparison({ videoA, videoB }: VideoComparisonProps) {
  const diff = videoA.engagement_rate - videoB.engagement_rate;
  const winner = diff > 0 ? "A" : "B";

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      <motion.div
        initial={{ scale: 0.9 }}
        animate={{ scale: 1 }}
        className="flex items-center justify-center gap-3 py-3 px-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20"
      >
        <span className="text-emerald-400 font-semibold text-sm">
          🏆 Video {winner} wins by {Math.abs(diff).toFixed(2)}% engagement
        </span>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 relative">
        <VideoCard video={videoA} index={0} onPlayHook={() => window.open(videoA.url, "_blank")} />
        
        <div className="hidden lg:flex absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-10">
          <motion.div
            animate={{ rotate: [0, 10, -10, 0] }}
            transition={{ duration: 2, repeat: Infinity }}
            className="w-10 h-10 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center shadow-xl"
          >
            <ArrowRightLeft size={16} className="text-slate-400" />
          </motion.div>
        </div>

        <VideoCard video={videoB} index={1} onPlayHook={() => window.open(videoB.url, "_blank")} />
      </div>
    </motion.div>
  );
}