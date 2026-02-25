"use client";

import { motion } from "framer-motion";

export default function StatCard({ title, value, suffix = "", accent = "indigo" }) {
  const accentClass = {
    indigo: "border-indigo-400/30",
    cyan: "border-cyan-400/30",
    emerald: "border-emerald-400/30",
    rose: "border-rose-400/30",
  }[accent] || "border-indigo-400/30";

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className={`glass-panel p-4 ${accentClass}`}
    >
      <p className="text-xs uppercase tracking-[0.2em] text-slate-300">{title}</p>
      <p className="mt-2 font-display text-3xl font-bold text-white">
        {value}
        <span className="text-base text-slate-300">{suffix}</span>
      </p>
    </motion.div>
  );
}
