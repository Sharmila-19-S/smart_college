"use client";

import { useState } from "react";
import Header from "@/components/Header";
import { apiUrl } from "@/lib/api";

export default function ReportsPage() {
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const q = new URLSearchParams();
  if (startDate) q.set("start_date", startDate);
  if (endDate) q.set("end_date", endDate);

  return (
    <section>
      <Header />
      <div className="glass-panel p-4">
        <h3 className="mb-3 font-display text-lg">Reports</h3>
        <div className="mb-4 grid gap-3 md:grid-cols-3">
          <div><label className="mb-1 block text-sm">Start Date</label><input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} /></div>
          <div><label className="mb-1 block text-sm">End Date</label><input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} /></div>
          <div><label className="mb-1 block text-sm">Range Preset</label><select><option>This Week</option><option>This Month</option><option>Last 30 Days</option></select></div>
        </div>
        <div className="flex gap-3">
          <a className="rounded-xl bg-indigo-500 px-4 py-2 font-semibold" href={`${apiUrl("/reports/csv")}?${q.toString()}`}>Download CSV</a>
        </div>
      </div>
    </section>
  );
}
