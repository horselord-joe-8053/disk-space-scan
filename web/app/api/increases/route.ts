import { Pool } from "pg";

const pool = new Pool({
  connectionString:
    process.env.DATABASE_URL ||
    "postgresql://postgres:postgres@127.0.0.1:15432/space_monitor",
});

const EMPTY = {
  period_minutes: null,
  top_n: null,
  min_increase_mb: null,
  last_specified_period: null,
  window_start: null,
  window_end: null,
  items: [],
  period_window_start: null,
  period_items: [],
  largest: [],
};

export async function GET() {
  try {
    const result = await pool.query(
      `SELECT period_minutes, top_n, min_increase_mb, last_specified_period,
              window_start, window_end, items, period_window_start, period_items, largest
       FROM rankings
       ORDER BY sampled_at DESC
       LIMIT 1`,
    );
    if (result.rows.length === 0) {
      return Response.json(EMPTY);
    }
    const row = result.rows[0];
    return Response.json({
      period_minutes: row.period_minutes,
      top_n: row.top_n,
      min_increase_mb: row.min_increase_mb ?? null,
      last_specified_period: row.last_specified_period ?? null,
      window_start: row.window_start ? new Date(row.window_start).toISOString() : null,
      window_end: row.window_end ? new Date(row.window_end).toISOString() : null,
      items: row.items ?? [],
      period_window_start: row.period_window_start
        ? new Date(row.period_window_start).toISOString()
        : null,
      period_items: row.period_items ?? [],
      largest: row.largest,
    });
  } catch {
    return Response.json(EMPTY);
  }
}
