"use client";

import { motion } from "framer-motion";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

interface EngagementBadgeProps {
  rate: number;
  size?: "sm" | "md" | "lg";
}

export function EngagementBadge({ rate, size = "md" }: EngagementBadgeProps) {
  const isHigh = rate >= 5;
  const isLow = rate < 3;

  const colors = isHigh
    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
    : isLow
    ? "bg-red-500/10 border-red-500/30 text-red-400"
    : "bg-amber-500/10 border-amber-500/30 text-amber-400";

  const Icon = isHigh ? TrendingUp : isLow ? TrendingDown : Minus;

  const sizeClasses = {
    sm: "px-2 py-1 text-xs",
    md: "px-3 py-1.5 text-sm",
    lg: "px-4 py-2 text-base",
  };

  return (
    <motion.div
      initial={{ scale: 0, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ type: "spring", stiffness: 500, damping: 30 }}
      className={`inline-flex items-center gap-1.5 rounded-lg border ${colors} ${sizeClasses[size]} font-semibold`}
    >
      <Icon size={size === "lg" ? 16 : 14} />
      <span>{rate.toFixed(2)}%</span>
    </motion.div>
  );
}