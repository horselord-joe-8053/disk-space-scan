<h1 id="plan-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">Refactor plan — web port</h1>

<h2 id="plan-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Scope](#plan-scope) — one port for the page and the API.
2. [Decisions](#plan-decisions) — the value frozen for execution.
3. [Readiness](#plan-readiness) — ambiguity gate for `implreftdd`.
4. [1. Phase — port config](#plan-phase-1)
5. [2. Phase — launcher](#plan-phase-2)
6. [Quality bar](#plan-quality)
7. [TDD bar](#plan-tdd)
8. [Deferred / follow-ups](#plan-deferred)

Execution is **`implreftdd`** on this file. This document does not implement the app.

<h2 id="plan-scope" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">1. Scope</h2>

The page and `GET /api/increases` are the same Next.js process. The browser calls `/api/increases` on that same origin. One config value chooses the port. Postgres stays on `15432`.

<h2 id="plan-decisions" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">2. Decisions</h2>

| Decision | Frozen value |
|----------|----------------|
| Key | `web_port` in `configs.yaml`. Integer. |
| Default | `47831`. Away from 3000, 8000, 8080, and the Postgres port `15432`. |
| Reject | Missing key, a boolean, a non-integer, a value below 1, a value above 65535. |
| Who reads it | `app.py`, through `sampler/config.py`. Next does not read the yaml file. |
| How Next hears it | `npm run dev -- -p {web_port}` and `PORT` set to the same number. |
| Stop | Kill the pid-file processes, listeners on the configured port, and the port recorded in `.run/pids.json`. When that file has no port yet, also check 3000, which is the old hardcoded default. |
| Page fetches | Stay relative (`/api/increases`, `/api/rescan`). No second port. |

<h2 id="plan-readiness" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">3. Readiness</h2>

No product choice is still open. One port, because splitting the API onto its own port would break the relative fetches. `implreftdd` can start at phase 1.

<h2 id="plan-phase-1" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">4. [X] 1. Phase — port config</h2>

- [X] Add `web_port: 47831` to `configs.yaml`, with a one-line comment that the page and the API share it.
- [X] `Config.web_port` returns it.
- [X] Reject a missing key, a boolean, `0`, and `65536`.
- [X] Existing snippet fixtures include the key so they still fail for the reason each test names.

<h2 id="plan-phase-2" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">5. [X] 2. Phase — launcher</h2>

- [X] `web_command(port)` is `npm run dev -- -p {port}`.
- [X] `listen_ports(configured, recorded)` includes the configured port. It also includes `recorded` when that differs. When `recorded` is missing, it includes `3000`.
- [X] `app.py` loads `web_port`, starts Next with that command and `PORT`, prints `http://localhost:{port}`, and writes the port into `.run/pids.json`.
- [X] `README.md` opens the page on that port.

<h2 id="plan-quality" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">6. Quality bar</h2>

| Phase | Test |
|-------|------|
| 1 Config | `tests/test_config.py`: repo file has `web_port == 47831`; omitted key raises; `0` and `65536` raise. |
| 2 Launcher | `tests/test_web_port.py`: the dev command carries `-p 47831`; a missing recorded port still stops 3000; a recorded port different from the config is included. |

No Docker and no Playwright. After the launcher change, restart and open the new port.

<h2 id="plan-tdd" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">7. TDD bar</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Phase</th><th>TDD mode</th><th>Test-first artifact</th><th>Red case</th><th>Green gate</th></tr>
</thead>
<tbody>
<tr><td>1 Port config</td><td>strict-TDD</td><td><code>tests/test_config.py</code></td><td>Repo config has no <code>web_port</code>, or <code>65536</code> is accepted</td><td><code>pytest tests/test_config.py</code></td></tr>
<tr><td>2 Launcher</td><td>strict-TDD</td><td><code>tests/test_web_port.py</code></td><td>The dev command has no <code>-p</code>, or a port change drops the old listener</td><td><code>pytest tests/test_web_port.py</code></td></tr>
</tbody>
</table>

<h2 id="plan-deferred" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">8. Deferred / follow-ups</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th>Item</th><th>Reason</th><th>Urgency</th><th>Recommended handling</th></tr>
</thead>
<tbody>
<tr><td>A separate API port</td><td>The page calls relative <code>/api</code> URLs. A second port needs absolute URLs and CORS.</td><td>Later</td><td>Keep one <code>web_port</code> unless the API moves out of Next</td></tr>
</tbody>
</table>
