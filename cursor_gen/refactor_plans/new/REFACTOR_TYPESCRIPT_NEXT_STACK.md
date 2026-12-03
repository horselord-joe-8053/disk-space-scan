<h1 id="plan-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">Refactor plan — TypeScript Next.js stack</h1>

<h2 id="plan-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Answer](#plan-answer) — `.tsx` and `.ts` can own this spec.
2. [Decisions](#plan-decisions) — behavior frozen for execution.
3. [Target shape](#plan-shape) — files and the request path.
4. [Readiness](#plan-readiness) — ambiguity gate for `implref`.
5. [1. Phase — config reader](#plan-phase-1)
6. [2. Phase — ranking rules](#plan-phase-2)
7. [3. Phase — disk measurement](#plan-phase-3)
8. [4. Phase — Postgres store](#plan-phase-4)
9. [5. Phase — one sample and the lock](#plan-phase-5)
10. [6. Phase — server page and rescan](#plan-phase-6)
11. [7. Phase — launcher](#plan-phase-7)
12. [8. Phase — remove Python](#plan-phase-8)
13. [Quality bar](#plan-quality)
14. [TDD bar](#plan-tdd)
15. [Deferred / follow-ups](#plan-deferred)

Execution is **`implref`** on this file, per `.cursor/rules/implref-resumimpl-refactor-plan-followthrough.mdc`. This document does not implement the app. Source modules to port are in this repo: `app.py`, `sampler/config.py`, `sampler/baseline.py`, `sampler/ranker.py`, `sampler/payload.py`, `sampler/measure.py`, `sampler/run.py`, `sampler/store.py`, `sampler/cli.py`, `sampler/schema.sql`, `web/app/page.tsx`, `web/app/api/increases/route.ts`, `web/app/api/rescan/route.ts`, `web/lib/bars.ts`, `web/lib/headings.ts`, `web/lib/rescan.ts`.

<h2 id="plan-answer" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">1. Answer</h2>

The application code can be only `.tsx` and `.ts`, talking to the existing `space_monitor` database. That matches the usual Next.js layout: a Server Component reads PostgreSQL, a small client component owns the button and the timer, and a server action runs one rescan.

Two Node processes remain. `next dev` serves the page. A second `.ts` process sleeps for `period_minutes` and runs `du`. A Server Component must not run `du` on each page view. The 30-minute loop is not a request.

These files stay, and they are not application logic: `configs.yaml`, `sampler/schema.sql`, `web/package.json`, and the existing `web/next.config.js`. No new `.js` application module is added. `web/tsconfig.json` already has `"allowJs": false`.

Python leaves after the TypeScript path is the one the launcher starts. Existing rows in `path_samples` and `rankings` stay. The schema text is reused, not redesigned.

<h2 id="plan-decisions" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">2. Decisions</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Decision</th><th>Frozen value</th></tr>
</thead>
<tbody>
<tr><td style="background:#e3f2fd">Where the code lives</td><td style="background:#e8f5e9"><code>web/lib/sampler/*.ts</code> for rules and measurement. <code>web/sampler-main.ts</code> for one pass or the loop. <code>web/launcher.ts</code> replaces <code>app.py</code>. The Next root stays <code>web/</code>.</td></tr>
<tr><td style="background:#e3f2fd">Who reads <code>configs.yaml</code></td><td style="background:#e8f5e9">One TypeScript loader, <code>web/lib/sampler/config.ts</code>. The same keys, defaults, and rejections as <code>sampler/config.py</code>. Next pages do not parse YAML themselves; they call that loader or read the stored ranking.</td></tr>
<tr><td style="background:#e3f2fd">Page data</td><td style="background:#e8f5e9"><code>web/app/page.tsx</code> is a Server Component. It loads the latest <code>rankings</code> row through <code>pg</code>. A database error yields the same empty payload <code>web/app/api/increases/route.ts</code> returns today, so the page shows “No sample yet.”</td></tr>
<tr><td style="background:#e3f2fd">Refresh</td><td style="background:#e8f5e9">A client component calls <code>router.refresh()</code> every 60 seconds. While a rescan is in flight, that refresh must not replace the lists on screen. The state machine in <code>web/lib/rescan.ts</code> stays.</td></tr>
<tr><td style="background:#e3f2fd">Rescan</td><td style="background:#e8f5e9">A server action in <code>web/app/actions.ts</code> calls <code>runOnce</code>. It does not spawn Python. <code>web/app/api/increases/route.ts</code> and <code>web/app/api/rescan/route.ts</code> are deleted in phase 6.</td></tr>
<tr><td style="background:#e3f2fd">Database</td><td style="background:#e8f5e9">PostgreSQL database <code>space_monitor</code> on <code>127.0.0.1:15432</code>. Driver stays <code>pg</code>. Default URL <code>postgresql://postgres:postgres@127.0.0.1:15432/space_monitor</code>, overridable with <code>DATABASE_URL</code>. No Prisma.</td></tr>
<tr><td style="background:#e3f2fd">Schema</td><td style="background:#e8f5e9">Keep <code>sampler/schema.sql</code>. <code>applySchema</code> splits on <code>;</code>, drops <code>--</code> lines, and runs one statement at a time. <code>CREATE TABLE IF NOT EXISTS</code> plus the four <code>ADD COLUMN IF NOT EXISTS</code> lines stay.</td></tr>
<tr><td style="background:#e3f2fd">Lock</td><td style="background:#e8f5e9"><code>PASS_LOCK_KEY = 9159001</code>. <code>pg_advisory_lock</code> before <code>du</code>. <code>pg_advisory_unlock</code> in <code>finally</code>. Roll back before unlock when the pass throws.</td></tr>
<tr><td style="background:#e3f2fd">Since last scan</td><td style="background:#e8f5e9">Newest stored stamp strictly older than the new sample. <code>period_minutes</code> is only the sleep.</td></tr>
<tr><td style="background:#e3f2fd">Day window</td><td style="background:#e8f5e9">Newest stamp at least <code>last_specified_period</code> days earlier (<code>days * 24 * 60</code> minutes). A shorter history leaves the day list empty. Do not label that history as 2 days.</td></tr>
<tr><td style="background:#e3f2fd">Filter</td><td style="background:#e8f5e9"><code>min_increase_mb</code> applies to both increase lists. A gain below the minimum is dropped. A gain equal to the minimum is kept. <code>0</code> keeps every positive gain. <code>top_n</code> applies to both lists. <code>largest</code> is unfiltered except for the top-n cut. No second candidate table.</td></tr>
<tr><td style="background:#e3f2fd">Measure</td><td style="background:#e8f5e9"><code>du -sk -x</code> on the expanded path. Display path keeps <code>~</code>. Blocks times 1024 are the stored bytes. A failed <code>du</code> skips that path. No <code>-L</code>. Do not add <code>~/Library/Containers</code>. Do not add the external SSD. APFS System and Preboot come from the container text that contains <code>/System/Volumes/Data</code>, via <code>diskutil apfs list</code>.</td></tr>
<tr><td style="background:#e3f2fd">UI</td><td style="background:#e8f5e9">Keep headings, empty copy, bar colors, and <code>barWidth</code> / <code>formatBytes</code>. Window line stays under each section.</td></tr>
<tr><td style="background:#e3f2fd">Port and stop</td><td style="background:#e8f5e9"><code>web_port</code> still chooses the one listener. <code>listen_ports</code> keeps the same rules, including port 3000 when no port was recorded. <code>stop</code> kills the sampler and the page only. It does not stop <code>fru-postgres</code>.</td></tr>
<tr><td style="background:#e3f2fd">Next version</td><td style="background:#e8f5e9">Stay on the installed Next 14 App Router. Do not add Tailwind in this plan. Do not upgrade Next.</td></tr>
<tr><td style="background:#e3f2fd">Entry command</td><td style="background:#e8f5e9">A root <code>package.json</code> is the only command surface. From the repo root: <code>npm start</code> (start when idle, otherwise restart), <code>npm run restart</code>, and <code>npm run stop</code>. Each script runs <code>tsx web/launcher.ts</code> with the matching argument. No shell wrapper and no <code>npm --prefix</code>.</td></tr>
</tbody>
</table>

<h2 id="plan-shape" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">3. Target shape</h2>

```mermaid
graph LR
  Dash["Dashboard.tsx"]
  Page["page.tsx"]
  Act["actions.ts"]
  Loop["sampler-main.ts"]
  Run["runOnce"]
  Du["du and diskutil"]
  DB[("Postgres")]
  Dash -->|60s refresh| Page
  Page --> DB
  Dash --> Act
  Act --> Run
  Loop --> Run
  Run --> Du
  Run --> DB
  classDef src fill:#e3f2fd,stroke:#1976d2,color:#0d47a1
  classDef mid fill:#ede7f6,stroke:#5e35b1,color:#311b92
  classDef ok fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20
  classDef risk fill:#ffebee,stroke:#c62828,color:#b71c1c
  class Dash,Page src
  class Act,Loop mid
  class Run,DB ok
  class Du risk
```

| File | Job |
|------|-----|
| `web/lib/sampler/config.ts` | Load and reject `configs.yaml`. |
| `web/lib/sampler/baseline.ts` | `selectPrevious` and `selectBaseline`. |
| `web/lib/sampler/ranker.ts` | `rank`. |
| `web/lib/sampler/payload.ts` | `buildPayload`. |
| `web/lib/sampler/measure.ts` | `parseApfsCapacity`, `duBytes`, `diskutilText`. |
| `web/lib/sampler/store.ts` | URL, `ensureDatabase`, `applySchema`. |
| `web/lib/sampler/run.ts` | `runOnce`, `runForever`, `PASS_LOCK_KEY`. |
| `web/lib/sampler/cli.ts` | `selectMode`. |
| `web/launcher.ts` | Start, restart, and stop. Same pid file `.run/pids.json`. |
| `web/sampler-main.ts` | `once` prints the payload JSON and a newline. No args, or `forever`, runs the loop. |
| `package.json` (repo root) | The single command surface: `start`, `restart`, and `stop`. |
| `web/app/page.tsx` | Server Component. Loads the latest ranking. |
| `web/app/actions.ts` | `rescan` server action. |
| `web/components/Dashboard.tsx` | Client UI: bars, headings, Rescan, 60-second refresh. |

Each new module starts with a one-line purpose comment. `README.md` drops `python app.py` when the launcher lands.

<h2 id="plan-readiness" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">4. Readiness</h2>

No product choice is still open. The visible lists, the yaml keys, the port, and the database stay. The change is which language runs them, and the page reads PostgreSQL on the server instead of fetching `/api/increases` after paint. `implref` can start at phase 1. Leave the running app alone until phase 7.

<h2 id="plan-phase-1" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">5. 1. Phase — config reader</h2>

- [ ] Add the `yaml` package to `web/` and load `configs.yaml` from `web/lib/sampler/config.ts`.
- [ ] Return `periodMinutes`, `topN`, `minIncreaseMb`, `lastSpecifiedPeriod`, `webPort`, and `watchPaths` (display path plus expanded path).
- [ ] Reject a missing file, a missing key, a boolean, and a non-integer. `periodMinutes`, `topN`, and `lastSpecifiedPeriod` minimum is 1. `minIncreaseMb` minimum is 0, and 0 is kept. `webPort` rejects `0` and `65536`.
- [ ] Reject an empty `watch_paths` list.
- [ ] Repo `configs.yaml` still reads as `webPort === 47831`, `minIncreaseMb === 100`, `lastSpecifiedPeriod === 2`, `periodMinutes === 30`, `topN === 5`.

<h2 id="plan-phase-2" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">6. 2. Phase — ranking rules</h2>

- [ ] Port `selectBaseline` and `selectPrevious` from `sampler/baseline.py`. A stamp 10 minutes older is ignored when the window is 30 minutes. A stamp 30 minutes older is chosen. The previous scan is the newest older stamp. A stamp 1 day older is ignored for a 2-day window. A stamp 2 days older is chosen.
- [ ] Port `rank` from `sampler/ranker.py`. Positive gains only. Drop a gain strictly below `minIncreaseBytes`. Keep a gain equal to the minimum. Sort by bytes descending, then path ascending. Cut at `topN`. No baseline yields `items: []` and still returns `largest`. A path present in only one batch is skipped for the increase list.
- [ ] Port the evidence order at a minimum of 0, the two-gain case, and the case that keeps a 1 GiB VM gain while dropping an 18 MB Cursor gain at 100 MB.
- [ ] Port `buildPayload` from `sampler/payload.py`. Byte fields are integers. Both item lists are sliced to `topN`.

<h2 id="plan-phase-3" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">7. 3. Phase — disk measurement</h2>

- [ ] Port `parseApfsCapacity`. On the sample in `tests/test_measure.py`, System is `13558980608`, Preboot is `11501957120`, and Data is absent. The disk7 container is ignored.
- [ ] `duBytes` runs `du` with arguments `-sk`, `-x`, and the expanded path. The last stdout field times 1024 is the byte count. A non-zero exit or empty stdout returns null.
- [ ] `diskutilText` runs `diskutil` with arguments `apfs`, `list`.
- [ ] Do not pass `-L`. Do not add watch paths.

<h2 id="plan-phase-4" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">8. 4. Phase — Postgres store</h2>

- [ ] `databaseUrl()` matches `sampler/store.py`: the default URL above, unless `DATABASE_URL` is set.
- [ ] `applySchema` splits `sampler/schema.sql` on `;` and drops full-line `--` comments. A test fixture with two statements and a comment runs as two calls.
- [ ] The schema file still contains `UNIQUE (sampled_at, path)`, `rankings`, `min_increase_mb`, `period_items`, `period_window_start`, `last_specified_period`, and at least four `ADD COLUMN IF NOT EXISTS` lines.
- [ ] `ensureDatabase` connects to the admin database `postgres` and creates `space_monitor` when it is missing. The default unit suite does not open a real connection.

<h2 id="plan-phase-5" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">9. 5. Phase — one sample and the lock</h2>

- [ ] `PASS_LOCK_KEY` is `9159001`.
- [ ] `runOnce` takes the advisory lock, measures, applies the schema, picks the previous stamp and the day-window stamp, ranks both lists with the same minimum, and inserts `path_samples` and one `rankings` row.
- [ ] A thrown measurement still unlocks. The fake client records `pg_advisory_unlock` on that path, and records a rollback before the unlock.
- [ ] `selectMode([])` and `selectMode(["forever"])` are the loop. `selectMode(["once"])` is one pass. Any other argv exits with status 2.
- [ ] `runForever` reloads config each pass and sleeps `periodMinutes * 60` seconds. The unit test uses an injected sleep so it does not wait.

<h2 id="plan-phase-6" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">10. 6. Phase — server page and rescan</h2>

- [ ] `web/app/page.tsx` has no `"use client"` and does not fetch `/api/increases`. It renders `Dashboard` with the latest ranking, or the empty payload when the query throws.
- [ ] `web/components/Dashboard.tsx` keeps the current headings, empty copy, colors, and the Rescan button. It refreshes through `router.refresh()` every 60 seconds.
- [ ] A click while `scanning` does not start a second run. A refresh that arrives during `scanning` does not replace the lists.
- [ ] `web/app/actions.ts` exports a server action that calls `runOnce` and returns the payload. Failure leaves the previous lists and shows “Rescan failed.”
- [ ] Delete `web/app/api/increases/route.ts` and `web/app/api/rescan/route.ts`.
- [ ] With the app running on `web_port`, open the page and confirm the since-scan heading, the day heading, the empty copy or the bars, and that Rescan disables itself while a scan is in flight.

<h2 id="plan-phase-7" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">11. 7. Phase — launcher</h2>

- [ ] Add `tsx` under `web/`. Add a root `package.json` whose `start` script runs `tsx web/launcher.ts`, whose `restart` script runs `tsx web/launcher.ts restart`, and whose `stop` script runs `tsx web/launcher.ts stop`.
- [ ] `webCommand(port)` remains `npm run dev -- -p {port}`.
- [ ] `listenPorts(configured, recorded)` matches `app.py`: always the configured port; the recorded port when it differs; port 3000 when no port was recorded.
- [ ] The sampler child is `tsx sampler-main.ts` with no extra args for the loop. Rescan does not spawn that child.
- [ ] The launcher sets `PORT`, `WATCHPACK_POLLING`, and `CHOKIDAR_USEPOLLING`, and removes `npm_config_devdir` from the child environment. `web/next.config.js` keeps its poll `watchOptions`.
- [ ] `stop` does not stop Postgres. Restart is stop, then start. No args starts when idle and otherwise restarts.
- [ ] Pid file stays `.run/pids.json` and still records `web_port`. The printed line is `page: http://localhost:{port}`.
- [ ] `README.md` documents `npm start`, `npm run restart`, and `npm run stop`, and states that both increase lists and the port are unchanged.

<h2 id="plan-phase-8" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">12. 8. Phase — remove Python</h2>

- [ ] Delete `app.py`, `sampler/*.py`, `sampler/__main__.py`, `tests/*.py`, `requirements.txt`, and `pytest.ini` after phase 7 is the running entry.
- [ ] Leave `sampler/schema.sql`. Leave `scripts/` and `war_stories/` alone.
- [ ] A repo search outside `.venv` and `web/node_modules` finds no `python -m sampler` and no `from sampler`.
- [ ] `npm --prefix web test` is still green.

<h2 id="plan-quality" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">13. Quality bar</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>Test</th><th>Comments and docs</th></tr>
</thead>
<tbody>
<tr><td style="background:#e3f2fd">1 Config</td><td style="background:#e8f5e9"><code>web/lib/sampler/config.test.ts</code> ports the cases in <code>tests/test_config.py</code>.</td><td style="background:#e8f5e9">File comment states this is the only YAML reader.</td></tr>
<tr><td style="background:#e3f2fd">2 Ranking</td><td style="background:#e8f5e9"><code>baseline.test.ts</code>, <code>ranker.test.ts</code>, <code>payload.test.ts</code> port <code>tests/test_baseline.py</code>, <code>tests/test_ranker.py</code>, and <code>tests/test_ranking_payload.py</code>.</td><td style="background:#e8f5e9">Comment on <code>rank</code> states the day list uses the same filter and that <code>largest</code> is not filtered by the minimum.</td></tr>
<tr><td style="background:#e3f2fd">3 Measure</td><td style="background:#e8f5e9"><code>measure.test.ts</code> ports <code>tests/test_measure.py</code> and asserts the <code>du</code> argv.</td><td style="background:#e8f5e9">Comment states <code>-x</code> and the absence of <code>-L</code> keep the walk off other disks and off symlink targets.</td></tr>
<tr><td style="background:#e3f2fd">4 Store</td><td style="background:#e8f5e9"><code>store.test.ts</code> ports the schema text checks in <code>tests/test_schema.py</code> and the statement split. No Docker.</td><td style="background:#e8f5e9">Comment states one <code>pg</code> call is one statement.</td></tr>
<tr><td style="background:#e3f2fd">5 One pass</td><td style="background:#e8f5e9"><code>run.test.ts</code> and <code>cli.test.ts</code> cover the lock order, the failure unlock, and <code>tests/test_sampler_cli.py</code>.</td><td style="background:#e8f5e9">Comment states the loop and the server action share <code>9159001</code>.</td></tr>
<tr><td style="background:#e3f2fd">6 Page</td><td style="background:#e8f5e9">A source test rejects <code>"use client"</code> and <code>/api/increases</code> in <code>page.tsx</code>. Existing <code>web/lib/rescan.test.ts</code> and <code>web/lib/headings.test.ts</code> stay green. Browser check of the live page.</td><td style="background:#e8f5e9">Comment on the page states the lists come from PostgreSQL during render.</td></tr>
<tr><td style="background:#e3f2fd">7 Launcher</td><td style="background:#e8f5e9"><code>web/launcher.test.ts</code> ports <code>tests/test_web_port.py</code> and asserts the sampler command is <code>tsx</code>, not <code>python</code>.</td><td style="background:#e8f5e9"><code>README.md</code> replaces the Python entry.</td></tr>
<tr><td style="background:#e3f2fd">8 Removal</td><td style="background:#e8f5e9">Search guard plus <code>npm --prefix web test</code>.</td><td style="background:#e8f5e9">README has no <code>python app.py</code> command.</td></tr>
</tbody>
</table>

No Playwright. The default suite does not need Docker. The page click in phase 6 is the full-path check.

<h2 id="plan-tdd" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">14. TDD bar</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>TDD mode</th><th>Test-first artifact</th><th>Red case</th><th>Green gate</th></tr>
</thead>
<tbody>
<tr><td>1 Config</td><td>strict-TDD</td><td><code>web/lib/sampler/config.test.ts</code></td><td>The repo file is not read as port 47831, or <code>65536</code> is accepted</td><td><code>npm --prefix web test -- lib/sampler/config.test.ts</code></td></tr>
<tr><td>2 Ranking</td><td>strict-TDD</td><td><code>baseline.test.ts</code>, <code>ranker.test.ts</code>, <code>payload.test.ts</code></td><td>A 1-day-old stamp is treated as the 2-day window, or an 18 MB gain survives a 100 MB minimum</td><td><code>npm --prefix web test -- lib/sampler/baseline.test.ts lib/sampler/ranker.test.ts lib/sampler/payload.test.ts</code></td></tr>
<tr><td>3 Measure</td><td>strict-TDD</td><td><code>web/lib/sampler/measure.test.ts</code></td><td>The disk7 container is counted, or <code>du</code> is invoked with <code>-L</code></td><td><code>npm --prefix web test -- lib/sampler/measure.test.ts</code></td></tr>
<tr><td>4 Store</td><td>strict-TDD</td><td><code>web/lib/sampler/store.test.ts</code></td><td>A two-statement schema is sent as one <code>pg</code> call</td><td><code>npm --prefix web test -- lib/sampler/store.test.ts</code></td></tr>
<tr><td>5 One pass</td><td>strict-TDD</td><td><code>run.test.ts</code>, <code>cli.test.ts</code></td><td>A thrown pass skips <code>pg_advisory_unlock</code>, or <code>once</code> is treated as the loop</td><td><code>npm --prefix web test -- lib/sampler/run.test.ts lib/sampler/cli.test.ts</code></td></tr>
<tr><td>6 Page</td><td>strict-TDD</td><td><code>web/app/page.source.test.ts</code></td><td><code>page.tsx</code> still contains <code>"use client"</code> or <code>/api/increases</code></td><td><code>npm --prefix web test</code>, then the browser check</td></tr>
<tr><td>7 Launcher</td><td>strict-TDD</td><td><code>web/launcher.test.ts</code></td><td>The sampler command still starts with <code>python</code>, or a missing recorded port drops 3000</td><td><code>npm --prefix web test -- launcher.test.ts</code></td></tr>
<tr><td>8 Removal</td><td>smoke-after-delete</td><td>Search outside <code>.venv</code> and <code>web/node_modules</code></td><td>No red-first test. After deletion, <code>python -m sampler</code> must be absent and the vitest suite must pass</td><td><code>npm --prefix web test</code></td></tr>
</tbody>
</table>

<h2 id="plan-deferred" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">15. Deferred / follow-ups</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Item</th><th>Reason</th><th>Urgency</th><th>Recommended handling</th></tr>
</thead>
<tbody>
<tr><td style="background:#e3f2fd">Upgrade Next, add Tailwind, or rewrite <code>next.config.js</code> as <code>.ts</code></td><td style="background:#fff8e1">The clean data path on Next 14 is the Server Component. A version upgrade is a separate change.</td><td style="background:#e8f5e9">Later</td><td>Leave the installed Next 14 app in place.</td></tr>
<tr><td style="background:#e3f2fd">Move <code>web/</code> up to the repo root</td><td style="background:#fff8e1">One folder is tidier. The behavior does not depend on it.</td><td style="background:#e8f5e9">Later</td><td>Keep the Next root at <code>web/</code>.</td></tr>
<tr><td style="background:#e3f2fd">Prisma or another ORM</td><td style="background:#fff8e1"><code>pg</code> already matches the small SQL surface.</td><td style="background:#e8f5e9">Later</td><td>Keep <code>pg</code> and <code>sampler/schema.sql</code>.</td></tr>
<tr><td style="background:#e3f2fd">Watch the external SSD, or discover paths outside <code>watch_paths</code></td><td style="background:#fff8e1">Already deferred by the earlier plans. This plan does not widen measurement.</td><td style="background:#e8f5e9">Later</td><td>Leave the watch list as written.</td></tr>
<tr><td style="background:#e3f2fd">Playwright</td><td style="background:#fff8e1">The page click is checked in the browser during phase 6.</td><td style="background:#e8f5e9">Later</td><td>Do not add a browser test runner here.</td></tr>
<tr><td style="background:#e3f2fd">A second API port</td><td style="background:#fff8e1">The page and the action share one origin.</td><td style="background:#e8f5e9">Later</td><td>Keep <code>web_port</code>.</td></tr>
</tbody>
</table>

Candidate lesson for a later war story, not written by this plan: the periodic `du` stays a second process. Putting it inside the Server Component would measure the disk on every page view and would hold the advisory lock during render.
