"use client";

import { useEffect, useState } from "react";
import Header from "@/components/Header";
import ZoneCard from "@/components/ZoneCard";
import { apiGet, apiPost, apiUrl, wsUrl } from "@/lib/api";

export default function LivePage() {
  const [data, setData] = useState({ zones: [] });
  const [source, setSource] = useState(null);
  const [mode, setMode] = useState("uploaded"); // uploaded | ipcam
  const [ipCamUrl, setIpCamUrl] = useState(process.env.NEXT_PUBLIC_IP_CAM_URL || "");
  const [ipCamDraft, setIpCamDraft] = useState(process.env.NEXT_PUBLIC_IP_CAM_URL || "");
  const [ipCamCounts, setIpCamCounts] = useState(null);
  const [ipCamFrameTick, setIpCamFrameTick] = useState(0);
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [z, s] = await Promise.all([apiGet("/zones"), apiGet("/current-input")]);
      setData(z);
      setSource(s?.has_input ? s : null);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to load zones");
    }
  };

  useEffect(() => {
    try {
      const savedMode = localStorage.getItem("sca_live_mode");
      const savedCam = localStorage.getItem("sca_ip_cam_url");
      if (savedMode === "uploaded" || savedMode === "ipcam") setMode(savedMode);
      if (savedCam) {
        setIpCamUrl(savedCam);
        setIpCamDraft(savedCam);
      }
    } catch (_) {
      // ignore storage errors
    }
    load().catch(console.error);
  }, []);

  useEffect(() => {
    const ws = new WebSocket(wsUrl());
    ws.onmessage = () => {
      load().catch(console.error);
    };
    const ping = setInterval(() => {
      if (ws.readyState === ws.OPEN) ws.send("ping");
    }, 5000);
    return () => {
      clearInterval(ping);
      ws.close();
    };
  }, []);

  useEffect(() => {
    if (mode !== "ipcam" || !ipCamUrl) {
      setIpCamCounts(null);
      setIpCamFrameTick(0);
      return;
    }

    let disposed = false;
    let inFlight = false;

    const runDetect = async () => {
      if (disposed || inFlight) return;
      inFlight = true;
      try {
        const out = await apiPost("/detect-ipcam-preview", { camera_url: ipCamUrl });
        if (disposed) return;
        await load();
        if (disposed) return;
        if (!out?.ok) {
          setError("IP camera frame is not readable. Check camera URL and network access.");
          setIpCamCounts(null);
        } else {
          setError("");
          setIpCamCounts(out?.zone_counts || null);
        }
      } catch (e) {
        if (!disposed) {
          setError(e.message || "IP camera detection failed");
          setIpCamCounts(null);
        }
      } finally {
        inFlight = false;
      }
    };

    runDetect().catch(console.error);
    const timer = setInterval(() => {
      runDetect().catch(console.error);
    }, 3000);

    return () => {
      disposed = true;
      clearInterval(timer);
    };
  }, [mode, ipCamUrl]);

  useEffect(() => {
    if (mode !== "ipcam" || !ipCamUrl) return;
    let disposed = false;

    const tick = () => {
      if (!disposed) setIpCamFrameTick(Date.now());
    };

    tick();
    const timer = setInterval(tick, 1000);
    return () => {
      disposed = true;
      clearInterval(timer);
    };
  }, [mode, ipCamUrl]);

  const applyIpCam = () => {
    setIpCamUrl(ipCamDraft.trim());
    try {
      localStorage.setItem("sca_ip_cam_url", ipCamDraft.trim());
      localStorage.setItem("sca_live_mode", "ipcam");
    } catch (_) {
      // ignore storage errors
    }
    setMode("ipcam");
  };

  const switchMode = (nextMode) => {
    setMode(nextMode);
    try {
      localStorage.setItem("sca_live_mode", nextMode);
    } catch (_) {
      // ignore storage errors
    }
  };

  const toggleZone = async (zoneId, fanOn, lightOn, override) => {
    try {
      await apiPost("/manual-control", { zone_id: zoneId, fan_on: fanOn, light_on: lightOn, manual_override: override });
      setToast(`Zone ${zoneId} updated`);
      load();
    } catch (e) {
      setToast(e.message);
    }
    setTimeout(() => setToast(""), 2200);
  };

  const viewZones = mode === "ipcam" && ipCamCounts
    ? data.zones.map((z) => ({ ...z, students_count: Number(ipCamCounts[String(z.zone_id)] || 0) }))
    : data.zones;
  const ipCamTotal = ipCamCounts
    ? Object.values(ipCamCounts).reduce((sum, v) => sum + Number(v || 0), 0)
    : null;
  const ipCamFrameUrl = ipCamUrl
    ? apiUrl(`/ipcam-frame?camera_url=${encodeURIComponent(ipCamUrl)}&ts=${ipCamFrameTick}`)
    : "";

  return (
    <section>
      <Header />
      {error ? <div className="mb-3 rounded-xl border border-rose-400/40 bg-rose-500/20 p-3 text-sm text-rose-100">{error}</div> : null}
      {toast ? <div className="mb-3 rounded-lg bg-indigo-500/40 p-2 text-sm">{toast}</div> : null}
      <div className="mb-3 glass-panel p-3">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <button
            className={`rounded-xl px-3 py-1.5 text-sm font-semibold ${mode === "uploaded" ? "bg-indigo-500 text-white" : "bg-slate-700/60 text-slate-200"}`}
            onClick={() => switchMode("uploaded")}
          >
            Uploaded Input
          </button>
          <button
            className={`rounded-xl px-3 py-1.5 text-sm font-semibold ${mode === "ipcam" ? "bg-indigo-500 text-white" : "bg-slate-700/60 text-slate-200"}`}
            onClick={() => switchMode("ipcam")}
          >
            IP Webcam
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            className="min-w-[320px] flex-1"
            placeholder="http://PHONE_IP:8080/video or /shot.jpg"
            value={ipCamDraft}
            onChange={(e) => setIpCamDraft(e.target.value)}
          />
          <button className="rounded-xl bg-cyan-500 px-3 py-2 text-sm font-semibold text-slate-900" onClick={applyIpCam}>
            Save IP Camera URL
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-300">
          Change this URL whenever phone IP changes. Example: <code>http://192.168.1.15:8080/video</code>
        </p>
      </div>
      <div className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
        <div className="glass-panel p-4">
          <h3 className="mb-3 font-display text-lg">Live Classroom View</h3>
          <div className="relative overflow-hidden rounded-xl border border-slate-700/50">
            {mode === "ipcam" ? (
              ipCamUrl ? (
                <img src={ipCamFrameUrl} alt="ip webcam stream" className="h-[420px] w-full object-cover" />
              ) : (
                <img src="/classroom-placeholder.png" alt="classroom" className="h-[420px] w-full object-cover" />
              )
            ) : source ? (
              source.media_type === "video" ? (
                <video src={source.input_url} className="h-[420px] w-full object-cover" autoPlay loop muted controls />
              ) : (
                <img src={source.input_url} alt={source.filename || "live input"} className="h-[420px] w-full object-cover" />
              )
            ) : (
              <img src="/classroom-placeholder.png" alt="classroom" className="h-[420px] w-full object-cover" />
            )}
            {mode === "ipcam" ? (
              <div className="pointer-events-none absolute left-3 top-3 z-10 rounded-full bg-slate-900/70 px-3 py-1 text-xs text-slate-100">
                People detected: {ipCamTotal === null ? "--" : ipCamTotal}
              </div>
            ) : null}
            <div className="pointer-events-none absolute inset-0 grid grid-cols-2 grid-rows-2 gap-1 p-2">
              {viewZones.map((z) => (
                <div key={z.zone_id} className={`rounded-md border text-xs font-semibold ${z.students_count > 0 ? "border-emerald-300 bg-emerald-500/25" : "border-slate-400/40 bg-slate-700/25"} p-2`}>
                  {mode === "ipcam" ? `Zone ${z.zone_id} (${z.students_count})` : `Zone ${z.zone_id}`}
                </div>
              ))}
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-300">
            Source: {mode === "ipcam" ? (ipCamUrl || "not set") : (source ? `${source.filename} (${source.media_type})` : "placeholder")}
          </p>
        </div>
        <div className="grid gap-3">
          {viewZones.map((zone) => (
            <ZoneCard key={zone.zone_id} zone={zone} onToggle={toggleZone} showIoT={mode === "uploaded"} showCounts={mode === "ipcam"} />
          ))}
        </div>
      </div>
    </section>
  );
}
