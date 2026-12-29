import { describe, expect, it } from "vitest";

import { detailMessage } from "./api";

describe("detailMessage", () => {
  it("reads a string detail", () => {
    expect(detailMessage({ detail: "Dataset not found." })).toBe("Dataset not found.");
  });

  it("joins FastAPI validation errors", () => {
    const body = {
      detail: [
        { loc: ["query", "limit"], msg: "Input should be less than or equal to 100" },
        { loc: ["query", "offset"], msg: "Input should be greater than or equal to 0" },
      ],
    };
    expect(detailMessage(body)).toBe(
      "Input should be less than or equal to 100; Input should be greater than or equal to 0",
    );
  });

  it.each([null, undefined, "text", {}, { error: "x" }, { detail: 42 }])(
    "returns null for %j",
    (body) => {
      expect(detailMessage(body)).toBeNull();
    },
  );
});
