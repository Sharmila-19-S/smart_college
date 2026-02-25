"use client";

import { Fan, Lightbulb } from "lucide-react";

export default function ZoneCard({ zone, onToggle, showIoT = true, showCounts = true }) {
  return (
    <div className="glass-panel p-4">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="font-display text-lg">Zone {zone.zone_id}</h4>
        <span className={`rounded-full px-2 py-1 text-xs ${zone.students_count > 0 ? "bg-emerald-500/30 text-emerald-200" : "bg-slate-600/40 text-slate-300"}`}>
          {zone.students_count > 0 ? "Active" : "Idle"}
        </span>
      </div>
      {showCounts ? <p className="mb-3 text-sm text-slate-300">Students: {zone.students_count}</p> : null}
      {showIoT ? (
        <>
          <div className="mb-4 grid grid-cols-2 gap-2 text-xs">
            <span className="chip"><Fan size={12} /> Fan: {zone.fan_on ? "ON" : "OFF"}</span>
            <span className="chip"><Lightbulb size={12} /> Light: {zone.light_on ? "ON" : "OFF"}</span>
          </div>
          <label className="mb-2 flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={zone.manual_override} onChange={(e) => onToggle(zone.zone_id, zone.fan_on, zone.light_on, e.target.checked)} />
            Manual Override
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button className="rounded-xl bg-emerald-500/70 px-3 py-2 text-sm font-semibold" onClick={() => onToggle(zone.zone_id, true, true, zone.manual_override)}>Turn ON</button>
            <button className="rounded-xl bg-rose-500/70 px-3 py-2 text-sm font-semibold" onClick={() => onToggle(zone.zone_id, false, false, zone.manual_override)}>Turn OFF</button>
          </div>
        </>
      ) : null}
    </div>
  );
}
