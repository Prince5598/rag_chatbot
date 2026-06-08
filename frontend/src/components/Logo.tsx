"use client";

import { motion } from "framer-motion";

export function Logo({ size = 32 }: { size?: number }) {
  return (
    <motion.div
      className="relative flex items-center justify-center"
      style={{ width: size, height: size }}
      whileHover={{ scale: 1.05 }}
    >
      <div className="absolute inset-0 rounded-lg bg-gradient-to-br from-red-500 to-orange-600 opacity-20 blur-sm" />
      <div className="relative w-full h-full rounded-lg bg-gradient-to-br from-red-500 to-orange-600 flex items-center justify-center">
        <svg
          width={size * 0.6}
          height={size * 0.6}
          viewBox="0 0 24 24"
          fill="none"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M21 12a9 9 0 1 1-6.219-8.56" />
          <path d="M9 12l2 2 4-4" />
        </svg>
      </div>
    </motion.div>
  );
}