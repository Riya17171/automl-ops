import { describe, expect, it } from "vitest";

import { defaultDatasetName, formatBytes, validateDatasetFile } from "./files";

describe("validateDatasetFile", () => {
  it.each(["churn.csv", "CHURN.CSV", "data.parquet", "q4.sales.csv"])("accepts %s", (name) => {
    expect(validateDatasetFile({ name, size: 10 }, 100)).toBeNull();
  });

  it.each(["notes.xlsx", "csv", ".csv", "data.csv.zip", ""])("rejects %j", (name) => {
    expect(validateDatasetFile({ name, size: 10 }, 100)).toBe("Choose a CSV or Parquet file.");
  });

  it("rejects empty files", () => {
    expect(validateDatasetFile({ name: "a.csv", size: 0 }, 100)).toBe("This file is empty.");
  });

  it("accepts a file of exactly the limit and rejects one byte more", () => {
    expect(validateDatasetFile({ name: "a.csv", size: 2048 }, 2048)).toBeNull();
    expect(validateDatasetFile({ name: "a.csv", size: 2049 }, 2048)).toBe(
      "This file is 2.0 KB. The limit is 2.0 KB.",
    );
  });
});

describe("defaultDatasetName", () => {
  it("drops only the last extension", () => {
    expect(defaultDatasetName("q4.sales.csv")).toBe("q4.sales");
    expect(defaultDatasetName("churn.parquet")).toBe("churn");
    expect(defaultDatasetName("README")).toBe("README");
  });
});

describe("formatBytes", () => {
  it.each([
    [0, "0 B"],
    [1023, "1023 B"],
    [1536, "1.5 KB"],
    [20 * 1024, "20 KB"],
    [100 * 1024 * 1024, "100 MB"],
    [3 * 1024 ** 3, "3.0 GB"],
  ])("%d bytes is %s", (bytes, text) => {
    expect(formatBytes(bytes)).toBe(text);
  });
});
