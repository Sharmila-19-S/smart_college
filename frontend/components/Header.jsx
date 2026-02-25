"use client";

import { Moon, Sun, Wifi, Clock3 } from "lucide-react";
import { useEffect, useState } from "react";
import { getTheme, setTheme } from "@/lib/session";

export default function Header({ uptime = 0, status = "Online", espStatus = "Connected" }) {
  const [theme, setThemeState] = useState("dark");

  useEffect(() => {
    const t = getTheme();
    setThemeState(t);
    setTheme(t);
  }, []);

  const onToggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setThemeState(next);
    setTheme(next);
  };

  return (
    <header className="glass-panel mb-5 flex flex-wrap items-center justify-between gap-3 p-4">
      <div>
        <h2 className="font-display text-lg font-semibold">Smart College Automation</h2>
        <p className="text-sm text-slate-300">AI + IoT Monitoring Dashboard</p>
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="chip"><Wifi size={13} /> System: {status}</span>
        <span className="chip"><Wifi size={13} /> ESP: {espStatus}</span>
        <span className="chip"><Clock3 size={13} /> Uptime: {uptime}s</span>
        <button onClick={onToggleTheme} className="chip">
          {theme === "dark" ? <Sun size={13} /> : <Moon size={13} />}
          {theme === "dark" ? "Light" : "Dark"}
        </button>
      </div>
    </header>
  );
}
