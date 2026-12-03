export type ScanState = {
  scanning: boolean;
  error: string | null;
  requests: number;
};

export const idleScan: ScanState = { scanning: false, error: null, requests: 0 };

export function nextScanState(state: ScanState, event: "click" | "success" | "failure"): ScanState {
  if (event === "click") {
    if (state.scanning) return state;
    return { scanning: true, error: null, requests: state.requests + 1 };
  }
  if (event === "success") {
    return { scanning: false, error: null, requests: state.requests };
  }
  return { scanning: false, error: "Rescan failed.", requests: state.requests };
}
