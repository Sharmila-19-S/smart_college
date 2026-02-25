"use client";

import { useEffect, useState } from "react";
import Header from "@/components/Header";
import { DailyLineChart, MonthlyAreaChart, WeeklyBarChart, ZonePieChart } from "@/components/Charts";
import { apiGet } from "@/lib/api";

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiGet("/analytics")
      .then((d) => {
        setData(d);
        setError("");
      })
      .catch((e) => setError(e.message || "Failed to load analytics"));
  }, []);

  if (error) {
    return <section><Header /><div className="glass-panel p-6 text-rose-200">{error}</div></section>;
  }

  if (!data) {
    return <section><Header /><div className="glass-panel p-6">Loading analytics...</div></section>;
  }

  return (
    <section>
      <Header />
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="glass-panel p-4"><h3 className="mb-2 font-display text-lg">Daily Energy Usage</h3><DailyLineChart data={data.daily} /></div>
        <div className="glass-panel p-4"><h3 className="mb-2 font-display text-lg">Weekly Comparison</h3><WeeklyBarChart data={data.weekly} /></div>
        <div className="glass-panel p-4"><h3 className="mb-2 font-display text-lg">Monthly Trend</h3><MonthlyAreaChart data={data.monthly} /></div>
        <div className="glass-panel p-4"><h3 className="mb-2 font-display text-lg">Zone Energy Distribution</h3><ZonePieChart data={data.zone_distribution} /></div>
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="mb-3 font-display text-lg">Student Activity Heatmap (Zone Intensity)</h3>
          <div className="grid grid-cols-4 gap-2 md:grid-cols-8">
            {data.heatmap.map((cell, i) => (
              <div
                key={i}
                className="rounded-lg border border-slate-700/60 p-2 text-center text-xs"
                style={{ background: `rgba(16,185,129,${Math.min(0.85, cell.value / 35)})` }}
              >
                <p>{cell.x}</p>
                <p>{cell.y}</p>
                <p>{cell.value}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
