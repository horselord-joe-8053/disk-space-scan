<h1 id="plan-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">Refactor plan — minimum increase and rescan</h1>

<h2 id="plan-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Scope](#plan-scope) — filter, what stays tracked, rescan button.
2. [Tracking strategy](#plan-strategy) — why this is not a second list of 30 paths.
3. [Decisions](#plan-decisions) — values frozen for execution.
4. [Readiness](#plan-readiness) — ambiguity gate for `implreftdd`.
5. [1. Phase — min increase config](#plan-phase-1)
6. [2. Phase — store the threshold](#plan-phase-2)
7. [3. Phase — ranker filter](#plan-phase-3)
8. [4. Phase — payload and empty copy](#plan-phase-4)
9. [5. Phase — rescan command](#plan-phase-5)
10. [6. Phase — refresh button](#plan-phase-6)
11. [Quality bar](#plan-quality)
12. [TDD bar](#plan-tdd)
13. [Deferred / follow-ups](#plan-deferred)

Execution is **`implreftdd`** on this file (`.cursor/rules/tdd/implreftdd-resumimpl-refactor-plan-followthrough.mdc`). This document does not implement the app.

Parent plan, already shipped: `cursor_gen/refactor_plans/completed/REFACTOR_HOURLY_DISK_INCREASE.md`. This plan only changes the increase filter, the ranking payload, and the page header. Period, baseline, `top_n`, colors, and `python app.py` stay as that plan left them.

<h2 id="plan-scope" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">1. Scope</h2>

Three changes:

| Change | Where |
|--------|--------|
| Ignore an increase under `min_increase_mb` | `configs.yaml`, `sampler/config.py`, `sampler/ranker.py` |
| Keep the next comparison continuous | `path_samples` already stores every watch path every pass. Do not add a candidate table. |
| A refresh control that measures now and shows that pass | `python -m sampler once`, `POST /api/rescan`, button on `web/app/page.tsx` |

The live page (3 Dec 2026, about 18:57 AEDT) showed `/System/Volumes/VM` at +1.00 GiB and `~/Library/Application Support/Cursor` at +18 MB. The 18 MB row is the kind of gain this filter removes at the default of 100 MB. The 1.00 GiB row stays.

<h2 id="plan-strategy" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">2. Tracking strategy</h2>

A standing list of 30 candidates is the wrong extra store.

`sampler/run.py` already measures every `watch_paths` entry and the two APFS volumes on every pass, and `path_samples` keeps those rows. The next increase is `bytes_now - bytes_then` for the same display path. The on-screen list is only a cut of that comparison (`top_n` after the filter). Dropping Cursor from the screen does not drop Cursor from the next sample. A second table of 30 paths would repeat rows the watch list already retains, and it would still miss any directory that is not on the watch list.

What "consistent" needs, and what this plan does:

| Need | Decision |
|------|----------|
| A path just outside the top 5 must still have a baseline next period | Already true. Keep writing every measured path to `path_samples`. The filter applies only when building `items`. |
| Noise under a chosen size must leave the increase list | `min_increase_mb`. A gain below the minimum is omitted from `items`. The sample row is still written. |
| Paths that are not in `configs.yaml` | Out of scope. Discovering them needs a bounded walk and an eviction rule. That is a different plan. See [Deferred](#plan-deferred). |

Do not add `candidate_n`. Do not cap measurement at 30. Do not stop measuring a watch path because its gain was under the minimum.

<h2 id="plan-decisions" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">3. Decisions</h2>

| Decision | Frozen value |
|----------|----------------|
| Config key | `min_increase_mb`, integer, unit mebibytes. Compared as `min_increase_mb * 1024 * 1024` bytes. |
| Default | `100` in `configs.yaml`. At that value the live +18 MB row is hidden and the +1.00 GiB row remains. |
| Zero | `0` is valid and keeps every gain greater than zero. This is the off switch. |
| Reject | Missing key, a boolean, a non-integer, a value below 0. |
| Boundary | A gain strictly below the minimum is ignored. A gain equal to the minimum is kept. |
| Where it applies | `rank()` only. `largest` is unchanged. `path_samples` is unchanged. |
| Baseline | Unchanged from the parent plan. Compare the new sample with the newest older sample whose `sampled_at` is at least `period_minutes` earlier. Younger samples are ignored. |
| "Last time scan" | Means that baseline sample, not whichever sample is newest. A rescan a few minutes after another sample does not shorten the window to those few minutes. |
| Rescan | One new pass now, through the same `run_once` path as the period loop. Same baseline rule, same filter. |
| One pass at a time | `run_once` takes a Postgres advisory lock for the whole measure-and-write. The period loop and the button share it. The waiter blocks. It does not skip the pass. |
| Button | Header row, title on the left, icon button on the right. Accessible name `Rescan`. A second click while a scan is running does nothing. |
| Failure | The page keeps the payload it already shows and shows a short error. The 60 second poll stays. |
| Timeout | The route waits up to 180 seconds, then kills the child and returns 500. A later poll still picks up a row if the write already committed. |

<h2 id="plan-readiness" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">4. Readiness</h2>

No product choice is still open. `implreftdd` can start at phase 1.

| Checked | Result |
|---------|--------|
| Minimum size and unit | Frozen: `min_increase_mb`, default 100, 0 allowed |
| Equal-to-minimum | Kept |
| 30 candidates | Rejected as a store. Reason is in [Tracking strategy](#plan-strategy). Discovery is deferred, not half-specified. |
| Rescan versus the 30 minute baseline | Rescan writes a new sample. It does not compare with a sample younger than `period_minutes`. |
| Who measures | Python `run_once`. The Next route only starts that process and returns its JSON. |
| Page contract | `GET /api/increases` shape gains `min_increase_mb`. `items` is still at most `top_n`. |
| Existing evidence test | Stays green by calling `rank(..., min_increase_bytes=0)`. The five small MB gains remain the no-filter case. |

<h2 id="plan-phase-1" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">5. [X] 1. Phase — min increase config</h2>

- [X] Add `min_increase_mb: 100` to `configs.yaml`, with a one-line comment that gains under this size are left out of the increase list and that 0 keeps every positive gain.
- [X] `sampler/config.py` returns `min_increase_mb` on `Config`.
- [X] Reject a missing key, a boolean, a non-integer, and a value below 0. Accept 0.
- [X] Existing snippet fixtures in `tests/test_config.py` include `min_increase_mb` so they still fail for the reason each test names.

<h2 id="plan-phase-2" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">6. [X] 2. Phase — store the threshold</h2>

`CREATE TABLE IF NOT EXISTS` will not add a column to the rankings table that is already in Postgres. The schema text needs both shapes.

- [X] `sampler/schema.sql`: `rankings.min_increase_mb integer` on the create statement.
- [X] Same file: `ALTER TABLE rankings ADD COLUMN IF NOT EXISTS min_increase_mb integer`. Nullable, so rows already stored stay valid.
- [X] `run_once` writes the configured value on every new ranking row.

<h2 id="plan-phase-3" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">7. [X] 3. Phase — ranker filter</h2>

- [X] `rank(latest, baseline, top_n, min_increase_bytes=0)`. Default 0 keeps the current callers and `tests/test_ranker.py::test_evidence_order` green.
- [X] After the gain is computed, drop a gain that is `<= 0` or `< min_increase_bytes`. Then sort and cut at `top_n` as today.
- [X] `run_once` passes `config.min_increase_mb * 1024 * 1024`.
- [X] New fixture from the live page: VM gain `1024 * 1024 * 1024` bytes, Cursor gain `18 * 1024 * 1024` bytes, minimum `100 * 1024 * 1024`. `items` contains VM only.

<h2 id="plan-phase-4" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">8. [X] 4. Phase — payload and empty copy</h2>

- [X] `build_payload` adds `min_increase_mb` as an int. `GET /api/increases` returns that column. A missing column or a null reads as `null` in the JSON, not as a crash.
- [X] When `items` is empty and `window_start` is set, the page says `No path gained at least {min_increase_mb} MB in this window.`
- [X] When there is no sample, the page still says `No sample yet.` When `window_start` is null, it still says the baseline sentence from the parent plan. Those two sentences do not mention the minimum.

<h2 id="plan-phase-5" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">9. [X] 5. Phase — rescan command</h2>

- [X] `python -m sampler` with no arguments, or `forever`, stays the period loop. `python -m sampler once` runs `run_once` one time, prints the payload JSON to stdout, and exits 0.
- [X] Any other argument exits non-zero and prints nothing that the route would treat as a payload.
- [X] `run_once` runs `pg_advisory_lock` on one fixed bigint before measuring, and `pg_advisory_unlock` on that same key before the connection closes, including on failure.
- [X] File-level comment on the lock: the period loop and the rescan button share one pass.

<h2 id="plan-phase-6" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">10. [X] 6. Phase — refresh button</h2>

- [X] `POST /api/rescan` starts `.venv/bin/python -m sampler once` when that interpreter exists, otherwise `python -m sampler once`, with cwd at the repo root. It waits up to 180 seconds. Stdout JSON is the response body with status 200.
- [X] Non-zero exit, invalid JSON, or timeout: kill the child, respond 500 with `{ "error": "rescan failed" }`.
- [X] The page header is a row: `Disk increase` on the left, an icon button on the right. The button's accessible name is `Rescan`. The icon is a circular arrow.
- [X] Click sends one POST. While it is in flight the button is disabled and the label is `Scanning`. Another click in that state does not send a second request.
- [X] Success replaces the lists with the response. Failure leaves the lists as they were and shows `Rescan failed.` The 60 second poll keeps running and must not replace the lists while a scan is in flight.

<h2 id="plan-quality" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">11. Quality bar</h2>

Tests. The default suite still does not need Docker. No Playwright.

| Phase | Test |
|-------|------|
| 1 Config | `tests/test_config.py`: repo file has `min_increase_mb == 100`; omitted key raises `ConfigError`; `-1` raises; `0` loads. |
| 2 Schema | `tests/test_schema.py`: schema text contains `min_increase_mb` and `add column if not exists`. |
| 3 Ranker | `tests/test_ranker.py`: evidence order still holds at `min_increase_bytes=0`; the VM and Cursor fixture at 100 MB returns only VM. |
| 4 Payload | `tests/test_ranking_payload.py`: payload includes `min_increase_mb` as an int. |
| 5 Command | `tests/test_sampler_cli.py`: `once` selects a single pass; no args selects the loop; an unknown arg is rejected. `tests/test_rescan_lock.py`: `sampler/run.py` contains `pg_advisory_lock` and `pg_advisory_unlock` on the same key. |
| 6 Button | `web/lib/rescan.test.ts`: a click from idle enters scanning; a click during scanning stays scanning and does not count as a new request; success clears scanning; failure clears scanning and sets an error. |

Comments and docs:

- One-line comment on `min_increase_mb` in `configs.yaml` and on the advisory lock in `sampler/run.py`.
- `README.md`: mention `min_increase_mb` and the Rescan button. The button runs one sample immediately. It still uses the period baseline.

<h2 id="plan-tdd" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">12. TDD bar</h2>

One mode per phase. Write the named test, run it red, then write the code. Assumption for phase 5 and phase 6: the lock and the button state are asserted without a live `du` or a browser. The implementer still loads the page and clicks Rescan once after phase 6, because that click is the only full path through Postgres.

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>TDD mode</th><th>Test-first artifact</th><th>Red case</th><th>Green gate</th></tr>
</thead>
<tbody>
<tr><td>1 Config</td><td>strict-TDD</td><td><code>tests/test_config.py</code></td><td>Repo config has no <code>min_increase_mb</code>, or <code>0</code> is rejected</td><td><code>pytest tests/test_config.py</code></td></tr>
<tr><td>2 Schema</td><td>strict-TDD</td><td><code>tests/test_schema.py</code></td><td>Schema text has no <code>min_increase_mb</code> column add</td><td><code>pytest tests/test_schema.py</code></td></tr>
<tr><td>3 Ranker</td><td>strict-TDD</td><td><code>tests/test_ranker.py</code></td><td>An 18 MB gain is kept when the minimum is 100 MB</td><td><code>pytest tests/test_ranker.py</code></td></tr>
<tr><td>4 Payload</td><td>strict-TDD</td><td><code>tests/test_ranking_payload.py</code></td><td>Payload omits <code>min_increase_mb</code></td><td><code>pytest tests/test_ranking_payload.py</code></td></tr>
<tr><td>5 Rescan command</td><td>strict-TDD</td><td><code>tests/test_sampler_cli.py</code>, <code>tests/test_rescan_lock.py</code></td><td><code>once</code> is not a single pass, or <code>run.py</code> has no advisory lock</td><td><code>pytest tests/test_sampler_cli.py tests/test_rescan_lock.py</code></td></tr>
<tr><td>6 Refresh button</td><td>strict-TDD</td><td><code>web/lib/rescan.test.ts</code></td><td>A click during scanning starts another request</td><td><code>npm test</code> inside <code>web/</code></td></tr>
</tbody>
</table>

<h2 id="plan-deferred" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">13. Deferred / follow-ups</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Item</th><th>Reason</th><th>Urgency</th><th>Recommended handling</th></tr>
</thead>
<tbody>
<tr><td>Discover paths outside <code>watch_paths</code>, capped at 30</td><td>Needs a bounded walk, an eviction rule, and a decision about protected directories. The current watch list is already sampled in full, so the cap would not make these increases more consistent.</td><td>Later</td><td>A separate plan if the user wants growth found outside the yaml list</td></tr>
<tr><td>Show more than <code>top_n</code> increase rows</td><td>Not requested. The filter shortens the list; it does not raise the cap.</td><td>Later</td><td>Leave <code>top_n</code> at 5</td></tr>
</tbody>
</table>
