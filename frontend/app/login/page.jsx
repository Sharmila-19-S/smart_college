"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { apiPost } from "@/lib/api";
import { setToken } from "@/lib/session";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [msg, setMsg] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    try {
      const data = await apiPost("/auth/login", { username, password });
      setToken(data.access_token);
      setMsg("Login successful");
      setTimeout(() => router.push("/"), 600);
    } catch (err) {
      setMsg(err.message);
    }
  };

  return (
    <section className="flex min-h-[80vh] items-center justify-center">
      <form className="glass-panel w-full max-w-md p-6" onSubmit={onSubmit}>
        <h2 className="mb-1 font-display text-2xl">Admin Login</h2>
        <p className="mb-4 text-sm text-slate-300">Secure control for manual override and reports.</p>
        <label className="mb-2 block text-sm">Username</label>
        <input className="mb-3 w-full" value={username} onChange={(e) => setUsername(e.target.value)} />
        <label className="mb-2 block text-sm">Password</label>
        <input className="mb-4 w-full" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button className="w-full rounded-xl bg-indigo-500 px-4 py-2 font-semibold" type="submit">Sign In</button>
        {msg ? <p className="mt-2 text-sm text-cyan-300">{msg}</p> : null}
      </form>
    </section>
  );
}
