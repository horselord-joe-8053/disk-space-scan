import { describe, expect, it } from "vitest";
import { barWidth, formatBytes } from "./bars";

describe("bars", () => {
  it("scales a gain against the largest gain", () => {
    expect(barWidth(4, 9)).toBe(44);
  });

  it("formats a 9 MiB gain as 9 MB", () => {
    expect(formatBytes(9437184)).toBe("9 MB");
  });
});
