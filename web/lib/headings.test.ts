import { describe, expect, it } from "vitest";
import { SINCE_SCAN_HEADING, periodHeading } from "./headings";

describe("headings", () => {
  it("names the since-last-scan list", () => {
    expect(SINCE_SCAN_HEADING).toBe("Biggest Increase Since Last Scan");
  });

  it("names a two-day window in the plural", () => {
    expect(periodHeading(2)).toBe("Biggest Increase In the Last 2 Days");
  });

  it("names a one-day window in the singular", () => {
    expect(periodHeading(1)).toBe("Biggest Increase In the Last 1 Day");
  });
});
