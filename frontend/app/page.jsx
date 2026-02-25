"use client";

import { useEffect, useMemo, useState } from "react";
import Header from "@/components/Header";
import StatCard from "@/components/StatCard";
import SkeletonCard from "@/components/SkeletonCard";
import { apiGet, wsUrl } from "@/lib/api";

export default function OverviewPage() {
  const [overview, setOverview] = useState(null);
  const [zones, setZones] = useState([]);
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");

  async function loadAll() {
    setError("");
    const [oRes, zRes, aRes] = await Promise.allSettled([apiGet("/overview"), apiGet("/zones"), apiGet("/activity")]);
    if (oRes.status === "fulfilled") setOverview(oRes.value);
    if (zRes.status === "fulfilled") setZones(zRes.value.zones || []);
    if (aRes.status === "fulfilled") setLogs((aRes.value || []).slice(0, 8));

    const failed = [oRes, zRes, aRes].find((x) => x.status === "rejected");
    if (failed) setError(failed.reason?.message || "Failed to load dashboard data");
  }

  useEffect(() => {
    loadAll().catch(console.error);
    const ws = new WebSocket(wsUrl());
    ws.onmessage = () => {
      loadAll().catch(console.error);
    };
    const ping = setInterval(() => {
      if (ws.readyState === ws.OPEN) ws.send("ping");
    }, 5000);
    return () => {
      clearInterval(ping);
      ws.close();
    };
  }, []);

  const active = useMemo(() => zones.filter((z) => z.students_count > 0).length, [zones]);

  return (
    <section>
      <Header uptime={overview?.uptime_seconds || 0} status={overview?.system_status || "--"} espStatus={overview?.esp_status || "--"} />
      {error ? <div className="mb-3 rounded-xl border border-rose-400/40 bg-rose-500/20 p-3 text-sm text-rose-100">{error}</div> : null}
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {!overview
          ? Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)
          : (
            <>
              <StatCard title="Total Energy Saved" value={overview.total_energy_saved} suffix=" kWh" />
              <StatCard title="Total Cost Saved" value={overview.total_cost_saved} suffix=" INR" />
              <StatCard title="Active Zones" value={active} />
              <StatCard title="Live Status" value={overview.system_status} />
            </>
          )}
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <div className="glass-panel p-4">
          <h3 className="mb-3 font-display text-lg">Zone Snapshot</h3>
          <div className="grid gap-3 md:grid-cols-2">
            {zones.map((z) => (
              <div key={z.zone_id} className="rounded-xl border border-slate-700/60 bg-slate-800/40 p-3">
                <p className="font-semibold">Zone {z.zone_id}</p>
                <p className="text-xs text-slate-300">Fan: {z.fan_on ? "ON" : "OFF"} | Light: {z.light_on ? "ON" : "OFF"}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-4">
          <h3 className="mb-3 font-display text-lg">Activity Logs</h3>
          <div className="space-y-2 text-sm">
            {logs.map((l) => (
              <p key={l.id} className="rounded-lg border border-slate-700/60 bg-slate-900/40 p-2 text-slate-300">{l.message}</p>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
