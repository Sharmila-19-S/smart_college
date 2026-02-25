"use client";

import { useRef, useState } from "react";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Header from "@/components/Header";
import { apiGet, apiUpload } from "@/lib/api";

export default function InputPage() {
  const router = useRouter();
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [liveSource, setLiveSource] = useState(null);
  const [msg, setMsg] = useState("");

  const loadCurrentSource = async () => {
    try {
      const data = await apiGet("/current-input");
      setLiveSource(data?.has_input ? data : null);
    } catch (_) {
      setLiveSource(null);
    }
  };

  useEffect(() => {
    loadCurrentSource();
  }, []);

  const pick = (f) => {
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
  };

  const onDrop = (e) => {
    e.preventDefault();
    pick(e.dataTransfer.files?.[0]);
  };

  const upload = async () => {
    if (!file) return;
    try {
      setMsg("Uploading... this will become Live View source");
      await apiUpload(file);
      setMsg("Live source updated. Redirecting to Live View...");
      await loadCurrentSource();
      setTimeout(() => router.push("/live"), 700);
    } catch (e) {
      setMsg(e.message);
    }
  };

  return (
    <section>
      <Header />
      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div
          className="glass-panel flex min-h-[320px] cursor-pointer flex-col items-center justify-center border-2 border-dashed border-indigo-400/50 p-4 text-center"
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => e.preventDefault()}
          onDrop={onDrop}
        >
          <input ref={inputRef} type="file" className="hidden" accept="image/*,video/*" onChange={(e) => pick(e.target.files?.[0])} />
          <p className="font-display text-xl">Drag & Drop Image/Video</p>
          <p className="text-sm text-slate-300">or click to browse</p>
          {preview ? (
            file?.type.startsWith("video") ? (
              <video src={preview} className="mt-4 max-h-72 rounded-lg" controls />
            ) : (
              <img src={preview} alt="preview" className="mt-4 max-h-72 rounded-lg" />
            )
          ) : null}
          <button className="mt-4 rounded-xl bg-indigo-500 px-4 py-2 font-semibold" onClick={(e) => { e.stopPropagation(); upload(); }}>Set As Live Input</button>
          {msg ? <p className="mt-2 text-sm text-cyan-300">{msg}</p> : null}
        </div>

        <div className="glass-panel p-4">
          <h3 className="mb-3 font-display text-lg">Current Live Source</h3>
          {liveSource ? (
            <div className="space-y-2 text-sm">
              <p>File: {liveSource.filename}</p>
              <p>Type: {liveSource.media_type}</p>
              <p>Updated: {liveSource.updated_at || "-"}</p>
              <button className="rounded-xl bg-cyan-500 px-4 py-2 font-semibold text-slate-900" onClick={() => router.push("/live")}>Open Live View</button>
            </div>
          ) : (
            <p className="text-sm text-slate-300">No live source set yet. Upload image/video to start Live View.</p>
          )}
        </div>
      </div>
    </section>
  );
}
