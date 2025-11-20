import { describe, expect, it } from "vitest";
import { humanizeOperator, sanitizeState } from "../DataFrameExplorerPlugin";

describe("sanitizeState", () => {
  it("provides defaults when state is undefined", () => {
    const result = sanitizeState(undefined);
    expect(result).toEqual({
      search: "",
      filters: [],
      timeRange: null,
      bucketSeconds: expect.any(Number),
    });
  });

  it("normalizes values", () => {
    const normalized = sanitizeState({
      search: null,
      filters: [],
      timeRange: undefined,
      bucketSeconds: 0,
    });
    expect(normalized.search).toBe("");
    expect(normalized.bucketSeconds).toBeGreaterThan(0);
    expect(normalized.timeRange).toBeNull();
  });
});

describe("humanizeOperator", () => {
  it("humanizes comparison operators", () => {
    expect(humanizeOperator("==")).toBe("=");
    expect(humanizeOperator("!=")).toBe("≠");
    expect(humanizeOperator(">")).toBe(">");
  });
});
