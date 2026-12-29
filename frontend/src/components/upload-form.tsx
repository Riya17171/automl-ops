"use client";

import { useEffect, useId, useRef, useState } from "react";

import { ApiError, type Dataset, uploadDatasetWithProgress } from "@/lib/api";
import {
  ACCEPTED_EXTENSIONS,
  MAX_UPLOAD_BYTES,
  defaultDatasetName,
  formatBytes,
  validateDatasetFile,
} from "@/lib/files";

type Phase =
  | { kind: "idle" }
  | { kind: "uploading"; progress: number }
  | { kind: "done"; dataset: Dataset }
  | { kind: "failed"; message: string; requestId: string | null };

export function UploadForm() {
  const inputId = useId();
  const nameId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [fileError, setFileError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [phase, setPhase] = useState<Phase>({ kind: "idle" });

  // Cancel an upload still running when the user leaves the page.
  useEffect(() => () => abortRef.current?.abort(), []);

  const uploading = phase.kind === "uploading";

  function choose(candidate: File | undefined) {
    if (!candidate || uploading) return;
    setPhase({ kind: "idle" });
    const problem = validateDatasetFile(candidate);
    setFileError(problem);
    setFile(problem ? null : candidate);
    if (!problem) setName(defaultDatasetName(candidate.name));
  }

  async function upload(event: React.FormEvent) {
    event.preventDefault();
    if (!file || uploading) return;

    const controller = new AbortController();
    abortRef.current = controller;
    setPhase({ kind: "uploading", progress: 0 });
    try {
      const dataset = await uploadDatasetWithProgress(file, {
        name: name.trim() || undefined,
        signal: controller.signal,
        onProgress: (progress) => setPhase({ kind: "uploading", progress }),
      });
      setPhase({ kind: "done", dataset });
      setFile(null);
      setName("");
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        setPhase({ kind: "idle" });
      } else if (error instanceof ApiError) {
        setPhase({ kind: "failed", message: error.message, requestId: error.requestId });
      } else {
        setPhase({ kind: "failed", message: "Something went wrong.", requestId: null });
      }
    } finally {
      abortRef.current = null;
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  function reset() {
    setPhase({ kind: "idle" });
    setFile(null);
    setFileError(null);
    setName("");
  }

  if (phase.kind === "done") {
    const { dataset } = phase;
    return (
      <div className="rounded-lg border border-emerald-900 bg-emerald-950/40 p-6" role="status">
        <p className="font-medium text-emerald-300">Uploaded “{dataset.name}”</p>
        <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-sm">
          <dt className="text-zinc-500">File</dt>
          <dd className="text-zinc-200">{dataset.original_filename}</dd>
          <dt className="text-zinc-500">Format</dt>
          <dd className="uppercase text-zinc-200">{dataset.file_format}</dd>
          <dt className="text-zinc-500">Size</dt>
          <dd className="text-zinc-200">{formatBytes(dataset.size_bytes)}</dd>
          <dt className="text-zinc-500">ID</dt>
          <dd className="font-mono text-xs leading-5 text-zinc-400">{dataset.id}</dd>
        </dl>
        <button
          type="button"
          onClick={reset}
          className="mt-5 rounded-md bg-zinc-100 px-4 py-2 text-sm font-medium text-zinc-900 hover:bg-white"
        >
          Upload another
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={upload} className="space-y-5">
      <label
        htmlFor={inputId}
        onDragOver={(event) => {
          event.preventDefault();
          if (!uploading) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          choose(event.dataTransfer.files[0]);
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-12 text-center transition-colors focus-within:border-zinc-400 ${
          dragging
            ? "border-emerald-400 bg-emerald-950/30"
            : "border-zinc-700 bg-zinc-900 hover:border-zinc-500"
        } ${uploading ? "pointer-events-none opacity-60" : ""}`}
      >
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          accept={ACCEPTED_EXTENSIONS.join(",")}
          className="sr-only"
          disabled={uploading}
          onChange={(event) => choose(event.target.files?.[0])}
        />
        {file ? (
          <>
            <span className="font-medium text-white">{file.name}</span>
            <span className="mt-1 text-sm text-zinc-400">
              {formatBytes(file.size)} · click or drop to choose another file
            </span>
          </>
        ) : (
          <>
            <span className="font-medium text-white">Drop a CSV or Parquet file here</span>
            <span className="mt-1 text-sm text-zinc-400">
              or click to browse · up to {formatBytes(MAX_UPLOAD_BYTES)}
            </span>
          </>
        )}
      </label>

      {fileError && (
        <p className="text-sm text-red-400" role="alert">
          {fileError}
        </p>
      )}

      <div className="space-y-1.5">
        <label htmlFor={nameId} className="text-sm font-medium text-zinc-300">
          Dataset name
        </label>
        <input
          id={nameId}
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={255}
          placeholder="Defaults to the file name"
          disabled={uploading}
          className="w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-sm text-white placeholder:text-zinc-600 focus:border-zinc-400 focus:outline-none disabled:opacity-60"
        />
      </div>

      {phase.kind === "uploading" && (
        <div className="space-y-1.5">
          <div
            role="progressbar"
            aria-label="Upload progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(phase.progress * 100)}
            className="h-2 overflow-hidden rounded-full bg-zinc-800"
          >
            <div
              className="h-full bg-emerald-400 transition-[width] duration-150"
              style={{ width: `${phase.progress * 100}%` }}
            />
          </div>
          <p className="text-xs text-zinc-400">
            {phase.progress < 1
              ? `Uploading… ${Math.round(phase.progress * 100)}%`
              : "Checking the file…"}
          </p>
        </div>
      )}

      {phase.kind === "failed" && (
        <div className="rounded-md border border-red-900 bg-red-950/40 p-3 text-sm" role="alert">
          <p className="text-red-300">{phase.message}</p>
          {phase.requestId && (
            <p className="mt-1 font-mono text-xs text-red-400/70">Request ID: {phase.requestId}</p>
          )}
        </div>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={!file || uploading}
          className="rounded-md bg-zinc-100 px-4 py-2 text-sm font-medium text-zinc-900 hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
        >
          {uploading ? "Uploading…" : "Upload"}
        </button>
        {uploading && (
          <button
            type="button"
            onClick={() => abortRef.current?.abort()}
            className="rounded-md border border-zinc-700 px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-800"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
