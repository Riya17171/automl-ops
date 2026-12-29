/** Client-side checks for dataset files. The backend checks again; these just fail fast. */

export const ACCEPTED_EXTENSIONS = [".csv", ".parquet"] as const;

/** Matches the backend default (AUTOML_MAX_UPLOAD_BYTES). */
export const MAX_UPLOAD_BYTES =
  Number(process.env.NEXT_PUBLIC_MAX_UPLOAD_BYTES) || 100 * 1024 * 1024;

function extensionOf(filename: string): string {
  const dot = filename.lastIndexOf(".");
  return dot <= 0 ? "" : filename.slice(dot).toLowerCase();
}

/** Returns a message for the user, or null when the file looks fine. */
export function validateDatasetFile(
  file: { name: string; size: number },
  maxBytes: number = MAX_UPLOAD_BYTES,
): string | null {
  if (!(ACCEPTED_EXTENSIONS as readonly string[]).includes(extensionOf(file.name))) {
    return "Choose a CSV or Parquet file.";
  }
  if (file.size === 0) return "This file is empty.";
  if (file.size > maxBytes) {
    return `This file is ${formatBytes(file.size)}. The limit is ${formatBytes(maxBytes)}.`;
  }
  return null;
}

/** The name the backend would use: the file name without its extension. */
export function defaultDatasetName(filename: string): string {
  const ext = extensionOf(filename);
  return ext ? filename.slice(0, -ext.length) : filename;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value >= 10 ? value.toFixed(0) : value.toFixed(1)} ${units[unit]}`;
}
