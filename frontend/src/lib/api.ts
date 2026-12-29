/**
 * Typed client for the AutoML Ops backend.
 *
 * Every function throws ApiError when the request fails, with the message the
 * backend sent (FastAPI's `detail`) when there is one.
 */

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
  /\/+$/,
  "",
);

// --- Types mirroring backend/app/schemas -----------------------------------

export type Health = { status: string; version: string };

export type Dataset = {
  id: string;
  name: string;
  original_filename: string;
  file_format: "csv" | "parquet";
  size_bytes: number;
  row_count: number | null;
  column_count: number | null;
  created_at: string;
  updated_at: string;
};

export type DatasetList = {
  items: Dataset[];
  total: number;
  limit: number;
  offset: number;
};

export type DatasetPreview = {
  columns: { name: string; dtype: string }[];
  rows: unknown[][];
};

// --- Errors ------------------------------------------------------------------

export class ApiError extends Error {
  constructor(
    message: string,
    /** HTTP status, or 0 when the API could not be reached at all. */
    readonly status: number,
    readonly requestId: string | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** FastAPI sends `detail` as a string, or as a list of validation errors. */
export function detailMessage(body: unknown): string | null {
  if (!body || typeof body !== "object" || !("detail" in body)) return null;
  const detail = (body as { detail: unknown }).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => (item && typeof item === "object" && "msg" in item ? String(item.msg) : ""))
      .filter(Boolean)
      .join("; ");
  }
  return null;
}

// --- Request helper ----------------------------------------------------------

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError(`Cannot reach the API at ${API_URL}.`, 0);
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      detailMessage(body) ?? `Request failed with status ${response.status}.`,
      response.status,
      response.headers.get("x-request-id"),
    );
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

// --- Endpoints ---------------------------------------------------------------

export function getHealth(init?: RequestInit): Promise<Health> {
  return request("/health", init);
}

export function listDatasets(
  { limit = 20, offset = 0 }: { limit?: number; offset?: number } = {},
  init?: RequestInit,
): Promise<DatasetList> {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  return request(`/datasets?${query}`, init);
}

export function getDataset(id: string, init?: RequestInit): Promise<Dataset> {
  return request(`/datasets/${encodeURIComponent(id)}`, init);
}

export function previewDataset(id: string, rows = 20, init?: RequestInit): Promise<DatasetPreview> {
  return request(`/datasets/${encodeURIComponent(id)}/preview?rows=${rows}`, init);
}

export function deleteDataset(id: string): Promise<void> {
  return request(`/datasets/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function uploadDataset(file: File, name?: string): Promise<Dataset> {
  const form = new FormData();
  form.append("file", file);
  if (name) form.append("name", name);
  return request("/datasets", { method: "POST", body: form });
}

/**
 * Upload with progress reporting. fetch() cannot report upload progress, so this
 * uses XMLHttpRequest. Aborting the signal cancels the upload and rejects with an
 * AbortError.
 */
export function uploadDatasetWithProgress(
  file: File,
  {
    name,
    onProgress,
    signal,
  }: { name?: string; onProgress?: (fraction: number) => void; signal?: AbortSignal } = {},
): Promise<Dataset> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException("Upload cancelled.", "AbortError"));
      return;
    }

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}/datasets`);
    xhr.responseType = "json";

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress?.(event.loaded / event.total);
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(xhr.response as Dataset);
        return;
      }
      reject(
        new ApiError(
          detailMessage(xhr.response) ?? `Upload failed with status ${xhr.status}.`,
          xhr.status,
          xhr.getResponseHeader("x-request-id"),
        ),
      );
    };
    // Also fires when the server closes the connection early, e.g. on an oversized body.
    xhr.onerror = () =>
      reject(new ApiError(`The upload failed. Check that the API at ${API_URL} is running.`, 0));
    xhr.onabort = () => reject(new DOMException("Upload cancelled.", "AbortError"));
    signal?.addEventListener("abort", () => xhr.abort(), { once: true });

    const form = new FormData();
    form.append("file", file);
    if (name) form.append("name", name);
    xhr.send(form);
  });
}
