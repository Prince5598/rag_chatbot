"use client";

import { motion } from "framer-motion";

export function LoadingSpinner({ size = 24 }: { size?: number }) {
  return (
    <motion.div
      className="relative"
      style={{ width: size, height: size }}
      animate={{ rotate: 360 }}
      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
    >
      <div
        className="absolute inset-0 rounded-full border-2 border-transparent"
        style={{ borderTopColor: "#22d3ee", borderRightColor: "#22d3ee" }}
      />
    </motion.div>
  );
}

export function ProgressBar({ progress }: { progress: number }) {
  return (
    <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
      <motion.div
        className="h-full bg-gradient-to-r from-cyan-400 to-blue-500"
        initial={{ width: 0 }}
        animate={{ width: `${progress}%` }}
        transition={{ duration: 0.5, ease: "easeOut" }}
      />
    </div>
  );
}