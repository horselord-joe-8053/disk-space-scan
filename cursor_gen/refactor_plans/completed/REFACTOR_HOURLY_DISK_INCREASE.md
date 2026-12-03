<h1 id="plan-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">Refactor plan — hourly disk increase list</h1>

<h2 id="plan-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Scope](#plan-scope) — one entry script, one Next.js page, sampler, config keys.
2. [Evidence](#plan-evidence) — the one measured window.
3. [Decisions](#plan-decisions) — defaults frozen for execution.
4. [1. Phase — config contract](#plan-phase-1)
5. [2. Phase — snapshot store](#plan-phase-2)
6. [3. Phase — increase ranker](#plan-phase-3)
7. [4. Phase — sampler on the period](#plan-phase-4)
8. [5. Phase — read API](#plan-phase-5)
9. [6. Phase — one-page UI](#plan-phase-6)
10. [7. Phase — one entry point](#plan-phase-7)
11. [Quality bar](#plan-quality)
12. [TDD bar](#plan-tdd)
13. [Deferred / follow-ups](#plan-deferred)

Execution is **`implref`** on this file (`.cursor/rules/implref-resumimpl-refactor-plan-followthrough.mdc`). This document does not implement the app.

Readiness: the contradictions found on review (baseline rule, who serves the API, page refresh versus sample period, system volume missing from the watch list) are closed below. No product choice is still open.

<h2 id="plan-scope" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">1. Scope</h2>

One full-stack app. A Python process samples disk on `period_minutes` and writes Postgres. A Next.js app in `web/` serves one page and `GET /api/increases`. The page refetches that route every 60 seconds so a new sample shows up without a reload. The page does not run `du`.

Layout on disk:

| Path | Role |
|------|------|
| `app.py` | The only start, restart, and stop entry for the full app. |
| `configs.yaml` | `period_minutes`, `top_n`, `watch_paths`. Python is the only reader. |
| `sampler/` | Config loader, ranker, `du` pass, Postgres writer, period loop. |
| `web/` | Next.js one-page UI and the read route. |
| `.run/` | Pid file and the sampler and page logs. Gitignored. |
| `tests/` | Pytest. No Docker required for the default suite. |

Initial `configs.yaml`:

```yaml
# How often a new sample is taken, and how far back "increase" looks.
period_minutes: 30

# How many rows each list shows. The increase list may be shorter.
top_n: 5

# Internal-disk paths. du -sk -x, which does not follow symlinks.
watch_paths:
  - path: ~/Documents/My_Ultra_Arena_Fork
    category: Project files
  - path: ~/Documents/My_Ultra_Arena_Plus_Fork
    category: Project files
  - path: ~/anaconda3
    category: Python distribution
  - path: ~/projects/languages
    category: Project files
  - path: ~/Library/Application Support/Cursor
    category: Cursor data
  - path: ~/Library/Application Support/Google/Chrome
    category: Chrome profile
  - path: ~/.cache
    category: Download caches
  - path: ~/.cache/huggingface
    category: Download caches
  - path: ~/.cache/puppeteer
    category: Browser binaries
  - path: ~/.ollama/models
    category: Local model weights
  - path: /Applications
    category: Installed apps
  - path: /opt/homebrew
    category: Homebrew packages
  - path: /private/var
    category: System files
  - path: /System/Volumes/VM
    category: Memory swapped to disk
```

`du -sk` reports 1024-byte blocks. Store `blocks * 1024` as bytes. Persist the config path spelling (with `~`) for display, and measure the expanded path.

Also record two APFS volumes on every pass, from `diskutil apfs list` capacity consumed, so the absolute-size list can include them the way the mock does:

| Display path | Category | How |
|--------------|----------|-----|
| `apfs:system` | Operating system | System role volume on the internal container |
| `apfs:preboot` | Firmware and cryptexes | Preboot role volume on the internal container |

Stack:

| Piece | Role |
|-------|------|
| Python sampler | Measure, rank, write. Long-running loop. |
| Postgres | History. Database `space_monitor` on the existing `fru-postgres` container, host port `15432`, user `postgres`, password default `postgres` (see `fru-genai-analytics-new/tools/local/docker/docker-compose.local.yml`). No shared tables with fru. |
| `app.py` | Starts Postgres if the shared container is stopped, then the sampler and the page. Restart replaces those two processes and leaves Postgres running. |
| Next.js | One page. Reads the latest stored ranking. Does not parse `configs.yaml`. |

Touchpoint: `scripts/diagnose_recent_growth.sh` is the read-only diagnosis script. The running app is `app.py`.

<h2 id="plan-evidence" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">2. Evidence</h2>

Two samples of the same paths, 3 Dec 2026, 16:32 and 17:42 AEDT. Gains below are the largest positive deltas. They sit inside the 0.01 GiB rounding of the first sample, so the ranker must use **bytes**, not rounded GiB.

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Path</th><th>Byte gain (display)</th></tr>
</thead>
<tbody>
<tr><td>~/Library/Application Support/Cursor</td><td>+9 MB</td></tr>
<tr><td>~/projects/languages</td><td>+5 MB</td></tr>
<tr><td>~/anaconda3</td><td>+4 MB</td></tr>
<tr><td>~/.cache/puppeteer</td><td>+4 MB</td></tr>
<tr><td>/Applications</td><td>+4 MB</td></tr>
</tbody>
</table>

Swap gained 6.00 GiB after the 15:22 reboot, which is outside that window. Ollama models fell by 16 GiB at 17:06. A drop is not an increase. A second `du` of `My_Ultra_Arena_Fork` reported 2.59 GiB while `df` free space stayed near 32 GiB; do not treat that second reading as a confirmed shrink until a sample and `df` agree.

<h2 id="plan-decisions" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">3. Decisions</h2>

| Decision | Frozen value |
|----------|----------------|
| Period | `period_minutes: 30`. This is the sampler interval and the increase window. |
| Page refresh | The browser refetches `GET /api/increases` every 60 seconds. It does not wait `period_minutes` to poll. |
| List length | `top_n: 5` for both lists. |
| What the page shows | Increase bars, then absolute-size bars. One color per row, in this order, then repeat: `#1084FE`, `#FF6700`, `#00C972`, `#9159FE`, `#00BCA6`. |
| Baseline | Latest batch compared with the latest older batch whose `sampled_at` is at least `period_minutes` before the latest `sampled_at`. Batches younger than that are ignored. If no such older batch exists, `items` is empty. |
| Ranking | Descending byte gain. Tie break: path string ascending. |
| Largest | Top `top_n` rows of the latest batch by `bytes` descending. Tie break: path string ascending. Always filled once a sample exists. |
| Short increase list | If fewer than `top_n` paths have a gain greater than zero, return only those paths. Do not pad with zero-gain rows. |
| Who computes | The sampler writes the ranking. The Next route only reads the latest ranking row. |
| Layout | Colored option B plus the absolute-size bars. Mock: `canvases/increase-option-b-colored.canvas.tsx`. |
| Entry | One command, `python app.py`. No arguments starts a stopped app and restarts a running one. `restart` stops the sampler and the page, then starts them. `stop` stops those two and leaves `fru-postgres` running. |
| Dev watcher | Next dev polls every 1000 ms. It does not open one native watch per file. The launcher also raises the open-file soft limit toward 8192. |

<h2 id="plan-phase-1" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">4. [X] 1. Phase — config contract</h2>

- [X] Add `configs.yaml` at the repo root with the contents in [Scope](#plan-scope).
- [X] Add `sampler/config.py` that returns `period_minutes`, `top_n`, and the path plus category pairs, and expands `~` only for measurement.
- [X] Reject a missing file, a non-integer `period_minutes`, a `period_minutes` below 1, a non-integer `top_n`, a `top_n` below 1, and an empty `watch_paths`.
- [X] File-level comment: this module is the only reader of `configs.yaml`.

<h2 id="plan-phase-2" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">5. [X] 2. Phase — snapshot store</h2>

- [X] If `fru-postgres` is stopped, start that existing container. Do not create a second Postgres. Create database `space_monitor` if it is missing.
- [X] Connection default `postgresql://postgres:postgres@127.0.0.1:15432/space_monitor`, overridable by `DATABASE_URL`. One-line comment names port `15432`.
- [X] Table `path_samples`: `sampled_at timestamptz`, `path text`, `category text`, `bytes bigint`. One `sampled_at` value is shared by every row of a pass. Unique on (`sampled_at`, `path`).
- [X] Table `rankings`: `sampled_at`, `period_minutes`, `top_n`, `window_start`, `window_end`, `items jsonb`, `largest jsonb`. One row per pass.
- [X] Writer inserts the sample rows and the ranking row in a single transaction.

<h2 id="plan-phase-3" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">6. [X] 3. Phase — increase ranker</h2>

- [X] Pure function: latest batch, baseline batch or none, `top_n` → `items` and `largest`.
- [X] Gain is `bytes_now - bytes_then` for the same display path. Paths present in only one batch are skipped for `items`.
- [X] Drop gains that are zero or negative. Cut `items` at `top_n`.
- [X] `largest` is the latest batch only, cut at `top_n`.
- [X] A missing baseline yields `items: []` and a still-filled `largest`.
- [X] Unit fixtures use the five rows in [Evidence](#plan-evidence), a case with only two positive gains, and a missing-baseline case.

<h2 id="plan-phase-4" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">7. [X] 4. Phase — sampler on the period</h2>

- [X] One pass measures each watch path with `du -sk -x` plus the two APFS volumes, then writes samples and the ranking.
- [X] The loop sleeps `period_minutes` between passes. It re-reads config at the start of each pass.
- [X] The first pass stores a baseline ranking with empty `items`. The next pass that is at least `period_minutes` later can return a non-empty `items`.
- [X] Do not walk `~/Library/Containers`. Do not pass `du -L`. A `du` failure on one path stores no row for that path and continues the pass.

<h2 id="plan-phase-5" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">8. [X] 5. Phase — read API</h2>

- [X] `web/` Next.js route `GET /api/increases` reads the latest `rankings` row and returns it. It does not measure disk and does not read `configs.yaml`.
- [X] Response shape:

```json
{
  "period_minutes": 30,
  "top_n": 5,
  "window_start": "2026-12-03T16:32:00+11:00",
  "window_end": "2026-12-03T17:42:00+11:00",
  "items": [
    {"path": "~/Library/Application Support/Cursor", "category": "Cursor data", "bytes_gained": 9437184}
  ],
  "largest": [
    {"path": "~/Documents/My_Ultra_Arena_Fork", "category": "Project files", "bytes": 51313016832}
  ]
}
```

- [X] `window_start` is null on the first pass. `bytes_gained` and `largest[].bytes` are integers.
- [X] When no ranking exists yet, return 200 with `items: []`, `largest: []`, and null windows.

<h2 id="plan-phase-6" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">9. [X] 6. Phase — one-page UI</h2>

Chosen layout: [increase-option-b-colored.canvas.tsx](/Users/jameswang9311/.cursor/projects/Users-jameswang9311-space-monitor/canvases/increase-option-b-colored.canvas.tsx).

- [X] One page in `web/`. Increase bars first, absolute-size bars second. Bar length is the row value divided by the max value in that list. Colors follow the order in [Decisions](#plan-decisions).
- [X] The page fetches `/api/increases` on load and again every 60 seconds.
- [X] Show `window_start` and `window_end` from the payload. Format bytes on the page (MB under 1 GiB, GiB otherwise).
- [X] Empty `items` shows the window text and no fake gain rows. `largest` still renders when the payload has rows.

<h2 id="plan-phase-7" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">10. [X] 7. Phase — one entry point</h2>

The first page log filled with `Watchpack Error (watcher): Error: EMFILE: too many open files, watch`. The page still returned 200. The fix is polling, not a higher watch count, plus one script that starts the whole app.

- [X] `app.py` at the repo root is the only way to start, restart, and stop. Re-exec through `.venv/bin/python` when that interpreter exists.
- [X] `python app.py` with no arguments starts when nothing is running and no pid file exists, and otherwise restarts. `python app.py restart` stops then starts. `python app.py stop` stops the sampler and the page only.
- [X] Start brings up the existing `fru-postgres` container when it is stopped, waits until `SELECT 1` succeeds on port `15432`, then starts `python -m sampler` and `npm run dev`. Logs are `.run/sampler.log` and `.run/web.log`. Pids are `.run/pids.json`.
- [X] Stop does not run `docker stop`. It ends the pid-file processes, their children, a listener on port 3000 whose cwd is under `web/`, and a `python -m sampler` whose cwd is this repo.
- [X] The launcher drops `npm_config_devdir`, sets `PYTHONUNBUFFERED`, `WATCHPACK_POLLING`, and `CHOKIDAR_USEPOLLING`, and raises `RLIMIT_NOFILE` toward 8192.
- [X] `web/next.config.js` sets dev `watchOptions.poll` to 1000, `aggregateTimeout` to 300, and ignores `node_modules`, `.git`, and `.next`.
- [X] After `python app.py restart`, `.run/web.log` reaches Ready with no `EMFILE` line, and `GET /api/increases` returns the stored ranking.

<h2 id="plan-quality" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">11. Quality bar</h2>

Tests (default suite does not need Docker or a browser):

| Phase | Test |
|-------|------|
| 1 Config | `tests/test_config.py`: defaults `period_minutes == 30` and `top_n == 5`; missing key fails; `period_minutes: 0` fails; a string value fails; empty `watch_paths` fails. |
| 3 Ranker | `tests/test_ranker.py`: the evidence fixture orders Cursor, then languages, then the three +4 MB paths by path ascending; two positive gains return two rows; no baseline returns empty `items` and a filled `largest`. |
| 4 Baseline pick | `tests/test_baseline.py`: a batch 10 minutes older is ignored when `period_minutes` is 30; a batch 30 minutes older is chosen. |
| 5 Payload | `tests/test_ranking_payload.py`: builder output has `items` and `largest`; both byte fields are ints; neither list is longer than `top_n`. |

No Playwright in this plan. The page is checked by loading it against a fixture payload during phase 6.

Comments and docs:

- File-level purpose comment on the config loader, the ranker, and the sampler loop.
- `README.md`: one entry, `python app.py`, plus `restart` and `stop`. State that `stop` leaves Postgres running, that the first period has an empty increase list, and that the page refreshes every 60 seconds.

<h2 id="plan-tdd" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">12. TDD bar</h2>

This plan was first written under **`onlyref`**. The rows below are the **`onlyreftdd`** labels **`implreftdd`** must follow. One mode per phase. Write the named test, run it red, then write the code.

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>TDD mode</th><th>Test-first artifact</th><th>Red case</th><th>Green gate</th></tr>
</thead>
<tbody>
<tr><td>1 Config</td><td>strict-TDD</td><td><code>tests/test_config.py</code></td><td>Loader accepts <code>period_minutes: 0</code> or a missing file</td><td><code>pytest tests/test_config.py</code></td></tr>
<tr><td>2 Snapshot store</td><td>strict-TDD</td><td><code>tests/test_schema.py</code></td><td>Schema text has no unique <code>(sampled_at, path)</code> and no <code>rankings</code> table</td><td><code>pytest tests/test_schema.py</code></td></tr>
<tr><td>3 Ranker</td><td>strict-TDD</td><td><code>tests/test_ranker.py</code></td><td>Evidence order is wrong, or a missing baseline still returns gain rows</td><td><code>pytest tests/test_ranker.py</code></td></tr>
<tr><td>4 Sampler</td><td>strict-TDD</td><td><code>tests/test_baseline.py</code></td><td>A batch 10 minutes older is selected when the period is 30</td><td><code>pytest tests/test_baseline.py</code></td></tr>
<tr><td>5 Read API</td><td>strict-TDD</td><td><code>tests/test_ranking_payload.py</code></td><td>Payload omits <code>largest</code> or emits a non-int byte field</td><td><code>pytest tests/test_ranking_payload.py</code></td></tr>
<tr><td>6 One-page UI</td><td>strict-TDD</td><td><code>web/lib/bars.test.ts</code></td><td><code>barWidth(4, 9)</code> is not 44, or <code>formatBytes(9437184)</code> is not <code>9 MB</code></td><td><code>npm test</code> inside <code>web/</code></td></tr>
<tr><td>7 One entry point</td><td>follow-up, already run</td><td><code>app.py</code> and <code>web/next.config.js</code></td><td>Page log repeats <code>EMFILE</code> after Ready</td><td><code>python app.py restart</code>, then no <code>EMFILE</code> in <code>.run/web.log</code> and <code>GET /api/increases</code> returns 200</td></tr>
</tbody>
</table>

Phase 7 was added after the page was already serving. It has no new pytest. The green check is the restart above.

<h2 id="plan-deferred" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">13. Deferred / follow-ups</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Item</th><th>Reason</th><th>Urgency</th><th>Recommended handling</th></tr>
</thead>
<tbody>
<tr><td>External SSD (Docker image, Cursor globalStorage, Chrome cache)</td><td>Different volume; following symlinks would double-count</td><td>Later</td><td>A second watch list with the volume name stored on the sample</td></tr>
<tr><td>Hugging Face and Puppeteer cache deletion</td><td>Cleanup, not monitoring</td><td>Optional</td><td>Leave until the user asks</td></tr>
<tr><td>Playwright</td><td>One local page; pytest covers the ranking contract</td><td>Later</td><td>Add when the page gains a second route</td></tr>
</tbody>
</table>
