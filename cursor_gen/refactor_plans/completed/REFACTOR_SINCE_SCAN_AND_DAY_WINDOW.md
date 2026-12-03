<h1 id="plan-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">Refactor plan — since last scan and a day window</h1>

<h2 id="plan-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Scope](#plan-scope) — two increase sections.
2. [Decisions](#plan-decisions) — windows frozen for execution.
3. [Readiness](#plan-readiness) — ambiguity gate for `implreftdd`.
4. [1. Phase — day config](#plan-phase-1)
5. [2. Phase — store both windows](#plan-phase-2)
6. [3. Phase — two baselines](#plan-phase-3)
7. [4. Phase — payload](#plan-phase-4)
8. [5. Phase — page headings](#plan-phase-5)
9. [Quality bar](#plan-quality)
10. [TDD bar](#plan-tdd)
11. [Deferred / follow-ups](#plan-deferred)

Execution is **`implreftdd`** on this file. This document does not implement the app.

Parent plans, already shipped: `cursor_gen/refactor_plans/completed/REFACTOR_HOURLY_DISK_INCREASE.md` and `cursor_gen/refactor_plans/completed/REFACTOR_MIN_INCREASE_AND_RESCAN.md`. `min_increase_mb`, `top_n`, colors, and `python app.py` stay as those plans left them.

<h2 id="plan-scope" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">1. Scope</h2>

The page currently has one increase list. Its window is "at least `period_minutes` earlier." That list's heading becomes **Biggest Increase Since Last Scan**, and its numbers become the gain since the immediately previous sample. A second list, **Biggest Increase In the Last 2 Days**, uses a new day count from `configs.yaml`.

`period_minutes` remains how often the sampler sleeps. It is no longer an increase window.

<h2 id="plan-decisions" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">2. Decisions</h2>

| Decision | Frozen value |
|----------|----------------|
| Config key | `last_specified_period`, integer, unit days. Default `2`. |
| Reject | Missing key, a boolean, a non-integer, a value below 1. |
| Since last scan | Newest stored sample strictly older than the sample being written. The first sample has no previous sample, so that list is empty. |
| Day window | Newest stored sample at least `last_specified_period` days before the sample being written. Reuse `select_baseline` with `days * 24 * 60` minutes. No such sample means an empty list. |
| Minimum | `min_increase_mb` applies to both lists. A gain equal to the minimum is kept. |
| Length | `top_n` applies to both lists. |
| Stored fields | `items` and `window_start` are the since-last-scan list. New nullable columns: `period_items`, `period_window_start`, `last_specified_period`. |
| Headings | `Biggest Increase Since Last Scan`. `Biggest Increase In the Last {n} Day` when n is 1, otherwise `Days`. |
| Empty since-scan | No previous sample: `Increase list starts after the next scan.` Gains all under the minimum: `No path gained at least {min} MB since the last scan.` |
| Empty day window | No sample old enough: `No sample is {n} days old yet. This list starts once one is.` Gains all under the minimum: `No path gained at least {min} MB in the last {n} days.` |
| Largest | Unchanged. Still the latest sample, not filtered by the minimum. |

Samples on this machine start on 3 Dec 2026, so the 2-day list stays empty until a sample is two days older than the latest one. That empty sentence is the correct page, not a missing feature.

<h2 id="plan-readiness" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">3. Readiness</h2>

No product choice is still open. `implreftdd` can start at phase 1.

| Checked | Result |
|---------|--------|
| What "since last scan" compares | The immediately previous sample |
| What the day section compares | A sample at least `last_specified_period` days earlier |
| `period_minutes` | Sampler interval only |
| Missing history | Empty list plus the sentence above. Do not substitute the oldest sample and call it 2 days. |
| Both lists share | `min_increase_mb` and `top_n` |

<h2 id="plan-phase-1" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">4. [X] 1. Phase — day config</h2>

- [X] Add `last_specified_period: 2` to `configs.yaml`, with a one-line comment that this is the day window for the second increase list.
- [X] `sampler/config.py` returns it on `Config`.
- [X] Reject a missing key, a boolean, a non-integer, and a value below 1.
- [X] Existing snippet fixtures include the key so they still fail for the reason each test names.

<h2 id="plan-phase-2" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">5. [X] 2. Phase — store both windows</h2>

- [X] `sampler/schema.sql` create statement includes `period_window_start timestamptz`, `period_items jsonb`, and `last_specified_period integer`.
- [X] Same file adds each column with `ADD COLUMN IF NOT EXISTS`. Nullable, so rows already stored stay valid.
- [X] `run_once` writes all three on every new ranking row.

<h2 id="plan-phase-3" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">6. [X] 3. Phase — two baselines</h2>

- [X] `select_previous(stamps, latest)` returns the newest stamp strictly older than `latest`, or `None`.
- [X] The day window calls the existing `select_baseline` with `last_specified_period * 24 * 60` minutes.
- [X] `run_once` ranks twice with the same `min_increase_bytes`. `items` is the since-last-scan rank. `period_items` is the day-window rank. `largest` still comes from the latest batch only.

<h2 id="plan-phase-4" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">7. [X] 4. Phase — payload</h2>

- [X] `build_payload` adds `last_specified_period` as an int, `period_window_start`, and `period_items`. `period_items` is cut at `top_n`, and its byte fields are ints.
- [X] `GET /api/increases` returns those fields. A null `period_items` reads as `[]`. A null day count reads as `null`.

<h2 id="plan-phase-5" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">8. [X] 5. Phase — page headings</h2>

- [X] The first increase heading is `Biggest Increase Since Last Scan`. The second is `Biggest Increase In the Last {n} Days`, with `Day` when n is 1.
- [X] Each section shows its own window line, then its bars, using the empty sentences in [Decisions](#plan-decisions).
- [X] The single window line under the title goes away. Largest absolute size stays last.
- [X] `README.md` names both lists and states that the day list stays empty until a sample is that many days old.

<h2 id="plan-quality" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">9. Quality bar</h2>

Tests. The default suite still does not need Docker. No Playwright.

| Phase | Test |
|-------|------|
| 1 Config | `tests/test_config.py`: repo file has `last_specified_period == 2`; omitted key raises; `0` raises. |
| 2 Schema | `tests/test_schema.py`: schema text contains `period_items`, `period_window_start`, `last_specified_period`, and `add column if not exists` for each. |
| 3 Baselines | `tests/test_baseline.py`: a stamp 1 minute older is the previous scan; a stamp 1 day older is ignored for a 2-day window; a stamp 2 days older is chosen. |
| 4 Payload | `tests/test_ranking_payload.py`: payload includes `period_items` cut at `top_n` and `last_specified_period` as an int. |
| 5 Headings | `web/lib/headings.test.ts`: 2 days renders `Biggest Increase In the Last 2 Days`; 1 day renders `Day`. |

Comments and docs:

- One-line comment on `last_specified_period` in `configs.yaml`.
- `README.md` as in phase 5.

<h2 id="plan-tdd" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">10. TDD bar</h2>

One mode per phase. Write the named test, run it red, then write the code.

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>TDD mode</th><th>Test-first artifact</th><th>Red case</th><th>Green gate</th></tr>
</thead>
<tbody>
<tr><td>1 Day config</td><td>strict-TDD</td><td><code>tests/test_config.py</code></td><td>Repo config has no <code>last_specified_period</code>, or <code>0</code> is accepted</td><td><code>pytest tests/test_config.py</code></td></tr>
<tr><td>2 Store both windows</td><td>strict-TDD</td><td><code>tests/test_schema.py</code></td><td>Schema text has no <code>period_items</code></td><td><code>pytest tests/test_schema.py</code></td></tr>
<tr><td>3 Two baselines</td><td>strict-TDD</td><td><code>tests/test_baseline.py</code></td><td>A 1-day-old stamp is selected for a 2-day window</td><td><code>pytest tests/test_baseline.py</code></td></tr>
<tr><td>4 Payload</td><td>strict-TDD</td><td><code>tests/test_ranking_payload.py</code></td><td>Payload omits <code>period_items</code></td><td><code>pytest tests/test_ranking_payload.py</code></td></tr>
<tr><td>5 Page headings</td><td>strict-TDD</td><td><code>web/lib/headings.test.ts</code></td><td><code>periodHeading(2)</code> is not the 2-day title</td><td><code>npm test</code> inside <code>web/</code></td></tr>
</tbody>
</table>

<h2 id="plan-deferred" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">11. Deferred / follow-ups</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Item</th><th>Reason</th><th>Urgency</th><th>Recommended handling</th></tr>
</thead>
<tbody>
<tr><td>Show a partial day window from the oldest sample when history is shorter than the setting</td><td>That would label a few hours of growth as 2 days</td><td>Later</td><td>Keep the empty sentence until a sample is old enough</td></tr>
</tbody>
</table>
