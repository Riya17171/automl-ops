import type { Metadata } from "next";

import { UploadForm } from "@/components/upload-form";

export const metadata: Metadata = { title: "Upload dataset" };

export default function UploadDatasetPage() {
  return (
    <div className="max-w-2xl space-y-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-white">Upload a dataset</h1>
        <p className="mt-1 text-zinc-400">
          CSV or Parquet, one table per file, with column names in the first row. The file is
          stored as-is; profiling and cleaning come next.
        </p>
      </header>
      <UploadForm />
    </div>
  );
}
