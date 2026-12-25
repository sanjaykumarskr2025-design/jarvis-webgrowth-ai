import { describe, expect, it } from "vitest";
import { formatDate, formatLabel, formatMs } from "./utils";

describe("frontend utility helpers", () => {
  it("formats latency values cleanly", () => {
    expect(formatMs(124.7)).toBe("125 ms");
    expect(formatMs(null)).toBe("—");
  });

  it("formats traffic classification labels", () => {
    expect(formatLabel("likely_human")).toBe("Likely Human");
    expect(formatLabel("known_test_bot")).toBe("Known Test Bot");
  });

  it("handles missing or invalid dates safely", () => {
    expect(formatDate(null)).toBe("—");
    expect(formatDate("not-a-date")).toBe("—");
  });
});
