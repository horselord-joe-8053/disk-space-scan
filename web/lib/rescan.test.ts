import { describe, expect, it } from "vitest";
import { idleScan, nextScanState } from "./rescan";

describe("rescan", () => {
  it("starts one scan from idle", () => {
    const next = nextScanState(idleScan, "click");
    expect(next.scanning).toBe(true);
    expect(next.requests).toBe(1);
    expect(next.error).toBeNull();
  });

  it("ignores a click while a scan is running", () => {
    const scanning = nextScanState(idleScan, "click");
    const again = nextScanState(scanning, "click");
    expect(again).toEqual(scanning);
    expect(again.requests).toBe(1);
  });

  it("clears scanning after success", () => {
    const scanning = nextScanState(idleScan, "click");
    const done = nextScanState(scanning, "success");
    expect(done.scanning).toBe(false);
    expect(done.error).toBeNull();
    expect(done.requests).toBe(1);
  });

  it("clears scanning and keeps an error after failure", () => {
    const scanning = nextScanState(idleScan, "click");
    const failed = nextScanState(scanning, "failure");
    expect(failed.scanning).toBe(false);
    expect(failed.error).toBe("Rescan failed.");
    expect(failed.requests).toBe(1);
  });
});
