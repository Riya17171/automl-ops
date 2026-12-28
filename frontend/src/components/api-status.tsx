"use client";

import { useEffect, useState } from "react";

import { API_URL, ApiError, getHealth } from "@/lib/api";

type State =
  | { kind: "checking" }
  | { kind: "up"; version: string }
  | { kind: "down"; message: string };

/** Checks the backend from the browser, which is also how every other page will call it. */
export function ApiStatus() {
  const [state, setState] = useState<State>({ kind: "checking" });

  useEffect(() => {
    const controller = new AbortController();
    getHealth({ signal: controller.signal, cache: "no-store" })
      .then((health) => setState({ kind: "up", version: health.version }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setState({
          kind: "down",
          message: error instanceof ApiError ? error.message : "Unexpected error.",
        });
      });
    return () => controller.abort();
  }, []);

  const dot = {
    checking: "bg-zinc-500 animate-pulse",
    up: "bg-emerald-400",
    down: "bg-red-400",
  }[state.kind];

  return (
    <div className="flex items-start gap-3 rounded-lg border border-zinc-800 bg-zinc-900 p-4">
      <span className={`mt-1.5 size-2.5 shrink-0 rounded-full ${dot}`} aria-hidden />
      <div className="text-sm" role="status">
        <p className="font-medium text-white">
          {state.kind === "checking" && "Checking the API…"}
          {state.kind === "up" && `API online · v${state.version}`}
          {state.kind === "down" && "API offline"}
        </p>
        <p className="mt-0.5 text-zinc-400">
          {state.kind === "down" ? (
            <>
              {state.message} Start it with{" "}
              <code className="rounded bg-zinc-800 px-1 py-0.5 text-zinc-200">
                uv run uvicorn app.main:app --reload
              </code>{" "}
              in <code className="text-zinc-200">backend/</code>.
            </>
          ) : (
            API_URL
          )}
        </p>
      </div>
    </div>
  );
}
