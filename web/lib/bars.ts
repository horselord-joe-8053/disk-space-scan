/** Format sample bytes and scale a bar against the largest value in its list. */

export function barWidth(value: number, max: number): number {
  if (max <= 0) {
    return 0;
  }
  return Math.round((value / max) * 100);
}

export function formatBytes(bytes: number): string {
  const gib = 1024 ** 3;
  if (bytes >= gib) {
    return `${(bytes / gib).toFixed(2)} GiB`;
  }
  return `${Math.round(bytes / 1024 ** 2)} MB`;
}

export const BAR_COLORS = ["#1084FE", "#FF6700", "#00C972", "#9159FE", "#00BCA6"];
