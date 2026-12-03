export const SINCE_SCAN_HEADING = "Biggest Increase Since Last Scan";

export function periodHeading(days: number): string {
  const unit = days === 1 ? "Day" : "Days";
  return `Biggest Increase In the Last ${days} ${unit}`;
}
