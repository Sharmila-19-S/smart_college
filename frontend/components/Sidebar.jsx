"use client";

import Link from "next/link";
import { LayoutDashboard, Activity, Radar, FileText, Upload } from "lucide-react";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/live", label: "Live View", icon: Activity },
  { href: "/analytics", label: "Analytics", icon: Radar },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/input", label: "Input", icon: Upload },
];

export default function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="glass-panel sticky top-4 h-[calc(100vh-2rem)] p-4">
      <div className="mb-8">
        <p className="text-xs uppercase tracking-[0.2em] text-slate-300">Smart College</p>
        <h1 className="font-display text-xl font-bold">Automation AI</h1>
      </div>
      <nav className="space-y-2">
        {links.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition ${active ? "bg-indigo-500/40 text-white" : "text-slate-300 hover:bg-slate-700/40"}`}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
