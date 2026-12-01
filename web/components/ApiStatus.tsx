"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type State = "loading" | "ok" | "degraded" | "offline";

const LABELS: Record<State, string> = {
  loading: "Vérification de l'API…",
  ok: "API et base connectées",
  degraded: "API active, base indisponible",
  offline: "API hors ligne",
};

const DOTS: Record<State, string> = {
  loading: "bg-slate-500 animate-pulse",
  ok: "bg-emerald-400",
  degraded: "bg-amber-400",
  offline: "bg-rose-400",
};

export function ApiStatus() {
  const [state, setState] = useState<State>("loading");

  useEffect(() => {
    const controller = new AbortController();

    async function check() {
      try {
        const response = await fetch(`${API_URL}/health`, {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!response.ok) {
          setState("offline");
          return;
        }
        const body = (await response.json()) as { database?: string };
        setState(body.database === "ok" ? "ok" : "degraded");
      } catch {
        if (!controller.signal.aborted) setState("offline");
      }
    }

    void check();
    return () => controller.abort();
  }, []);

  return (
    <div className="flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.03] px-4 py-2 text-sm text-slate-300">
      <span className={`h-2 w-2 rounded-full ${DOTS[state]}`} />
      <span>{LABELS[state]}</span>
      <a
        href={`${API_URL}/docs`}
        target="_blank"
        rel="noreferrer"
        className="text-slate-400 transition hover:text-amber-300"
      >
        /docs
      </a>
    </div>
  );
}
