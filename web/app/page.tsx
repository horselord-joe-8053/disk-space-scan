"use client";

import { useEffect, useRef, useState } from "react";
import { BAR_COLORS, barWidth, formatBytes } from "../lib/bars";
import { SINCE_SCAN_HEADING, periodHeading } from "../lib/headings";
import { idleScan, nextScanState, type ScanState } from "../lib/rescan";

type Gain = { path: string; category: string; bytes_gained: number };
type Size = { path: string; category: string; bytes: number };
type Payload = {
  period_minutes: number | null;
  top_n: number | null;
  min_increase_mb: number | null;
  last_specified_period: number | null;
  window_start: string | null;
  window_end: string | null;
  items: Gain[];
  period_window_start: string | null;
  period_items: Gain[];
  largest: Size[];
};

function Bars({
  rows,
}: {
  rows: { path: string; category: string; value: number; label: string }[];
}) {
  const max = Math.max(...rows.map((row) => row.value), 0);
  return (
    <div style={{ display: "grid", gap: 14 }}>
      {rows.map((row, index) => (
        <div key={row.path}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
            <span>
              {index + 1}. {row.path}
            </span>
            <strong>{row.label}</strong>
          </div>
          <div style={{ height: 10, background: "#2a3140", marginTop: 4 }}>
            <div
              style={{
                height: 10,
                width: `${barWidth(row.value, max)}%`,
                background: BAR_COLORS[index % BAR_COLORS.length],
              }}
            />
          </div>
          <div style={{ color: "#9aa6b8", fontSize: 13 }}>{row.category}</div>
        </div>
      ))}
    </div>
  );
}

export default function Page() {
  const [data, setData] = useState<Payload | null>(null);
  const [scan, setScan] = useState<ScanState>(idleScan);
  const scanningRef = useRef(false);

  useEffect(() => {
    let stop = false;
    const load = () => {
      if (scanningRef.current) return;
      fetch("/api/increases")
        .then((response) => response.json())
        .then((payload: Payload) => {
          if (!stop && !scanningRef.current) setData(payload);
        })
        .catch(() => {
          if (!stop && !scanningRef.current) setData(null);
        });
    };
    load();
    const timer = setInterval(load, 60_000);
    return () => {
      stop = true;
      clearInterval(timer);
    };
  }, []);

  function onRescan() {
    if (scanningRef.current) return;
    scanningRef.current = true;
    setScan((current) => nextScanState(current, "click"));
    fetch("/api/rescan", { method: "POST" })
      .then(async (response) => {
        if (!response.ok) throw new Error("rescan failed");
        return response.json() as Promise<Payload>;
      })
      .then((payload) => {
        if (
          Array.isArray(payload.items) &&
          Array.isArray(payload.period_items) &&
          Array.isArray(payload.largest)
        ) {
          setData(payload);
        }
        setScan((current) => nextScanState(current, "success"));
      })
      .catch(() => {
        setScan((current) => nextScanState(current, "failure"));
      })
      .finally(() => {
        scanningRef.current = false;
      });
  }

  const periodItems = data?.period_items ?? [];
  const sinceItems = data?.items ?? [];
  const days = data?.last_specified_period;
  const dayUnit = days === 1 ? "day" : "days";
  const sinceWindow =
    data?.window_start && data.window_end ? `${data.window_start} to ${data.window_end}` : null;
  const periodWindow =
    data?.period_window_start && data.window_end
      ? `${data.period_window_start} to ${data.window_end}`
      : null;
  const sinceEmpty = !data?.window_end
    ? "No sample yet."
    : !data.window_start
      ? "Increase list starts after the next scan."
      : data.min_increase_mb != null
        ? `No path gained at least ${data.min_increase_mb} MB since the last scan.`
        : "No paths gained bytes in this window.";
  const periodEmpty = !data?.window_end
    ? "No sample yet."
    : !data.period_window_start
      ? `No sample is ${days ?? 2} ${days === 1 ? "day" : "days"} old yet. This list starts once one is.`
      : data.min_increase_mb != null
        ? `No path gained at least ${data.min_increase_mb} MB in the last ${days ?? 2} ${dayUnit}.`
        : "No paths gained bytes in this window.";

  return (
    <main style={{ maxWidth: 760, margin: "0 auto", padding: 24 }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <h1 style={{ fontSize: 28, fontWeight: 650, margin: 0 }}>Disk increase</h1>
        <button
          type="button"
          aria-label="Rescan"
          title="Rescan"
          disabled={scan.scanning}
          onClick={onRescan}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            background: "transparent",
            border: 0,
            color: "#9aa6b8",
            cursor: scan.scanning ? "default" : "pointer",
            font: "inherit",
          }}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              d="M20 12a8 8 0 1 1-2.3-5.7M20 4v6h-6"
            />
          </svg>
          {scan.scanning ? "Scanning" : null}
        </button>
      </header>
      {scan.error ? <p style={{ color: "#ff8a80" }}>{scan.error}</p> : null}
      <h2>{SINCE_SCAN_HEADING}</h2>
      {sinceWindow ? <p style={{ color: "#9aa6b8" }}>{sinceWindow}</p> : null}
      {data && sinceItems.length > 0 ? (
        <Bars
          rows={sinceItems.map((item) => ({
            path: item.path,
            category: item.category,
            value: item.bytes_gained,
            label: `+${formatBytes(item.bytes_gained)}`,
          }))}
        />
      ) : (
        <p style={{ color: "#9aa6b8" }}>{sinceEmpty}</p>
      )}
      <h2>{days != null ? periodHeading(days) : "Biggest Increase In the Last Period"}</h2>
      {periodWindow ? <p style={{ color: "#9aa6b8" }}>{periodWindow}</p> : null}
      {data && periodItems.length > 0 ? (
        <Bars
          rows={periodItems.map((item) => ({
            path: item.path,
            category: item.category,
            value: item.bytes_gained,
            label: `+${formatBytes(item.bytes_gained)}`,
          }))}
        />
      ) : (
        <p style={{ color: "#9aa6b8" }}>{periodEmpty}</p>
      )}
      <h2>Largest absolute size</h2>
      {data && data.largest.length > 0 ? (
        <Bars
          rows={data.largest.map((item) => ({
            path: item.path,
            category: item.category,
            value: item.bytes,
            label: formatBytes(item.bytes),
          }))}
        />
      ) : (
        <p style={{ color: "#9aa6b8" }}>No sizes yet.</p>
      )}
    </main>
  );
}
