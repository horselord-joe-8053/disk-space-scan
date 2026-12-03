<h1 id="war-stories-title" style="color:#0d47a1;font-size:1.5em;font-weight:700;border-bottom:2px solid #90caf9;padding-bottom:0.25em;margin-top:0">War stories</h1>

<h2 id="document-outline" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Document outline</h2>

1. [Reading guide](#reading-guide) — metadata and subsection labels.
2. [Story index](#story-index) — links to each story.
3. [1. Filter the displayed increase, keep every sample](#war-story-1)
4. [2. The sample clock is not the comparison window](#war-story-2)
5. [3. The page and the API share one port](#war-story-3)

<h2 id="reading-guide" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Reading guide</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th style="padding:8px">Field / label</th><th style="padding:8px">Meaning</th></tr>
</thead>
<tbody>
<tr><td style="background:#e3f2fd;padding:8px"><strong>creation</strong> / <strong>last_updated</strong></td><td style="background:#e8f5e9;padding:8px">YYMMDD-HHMMSS, local time.</td></tr>
<tr><td style="background:#e3f2fd;padding:8px"><strong>keywords</strong></td><td style="background:#e8f5e9;padding:8px">Grep-friendly index into problem area and stack.</td></tr>
<tr><td style="background:#e3f2fd;padding:8px"><strong>N.1–N.5</strong></td><td style="background:#e8f5e9;padding:8px">Context, root cause, key insight, resolution, takeaway.</td></tr>
</tbody>
</table>

<h2 id="story-index" style="color:#1565c0;font-size:1.22em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px;margin-top:1.1em">Story index</h2>

<table>
<thead>
<tr style="background:#1565c0;color:white"><th style="padding:8px">#</th><th style="padding:8px">Title</th><th style="padding:8px">Gist</th></tr>
</thead>
<tbody>
<tr><td style="background:#e3f2fd;padding:8px;text-align:right">1</td><td style="padding:8px;background:#fff3e0"><a href="#war-story-1">Filter the displayed increase, keep every sample</a></td><td style="padding:8px;background:#fff3e0">A top-N screen is not the set you measure next time.</td></tr>
<tr><td style="background:#e3f2fd;padding:8px;text-align:right">2</td><td style="padding:8px;background:#fff3e0"><a href="#war-story-2">The sample clock is not the comparison window</a></td><td style="padding:8px;background:#fff3e0">One interval can sleep the sampler. Each list picks its own baseline.</td></tr>
<tr><td style="background:#e3f2fd;padding:8px;text-align:right">3</td><td style="padding:8px;background:#fff3e0"><a href="#war-story-3">The page and the API share one port</a></td><td style="padding:8px;background:#fff3e0">Relative /api calls cannot move to a second listener.</td></tr>
</tbody>
</table>

<h2 id="war-story-1" style="color:#1565c0;margin-top:1.35em;margin-bottom:0.5em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px">1. Filter the displayed increase, keep every sample</h2>

**creation:** 261203-192200
**last_updated:** 261203-192200
**keywords:** design, data model design, postgres, sampling, baseline, top-n
**difficulty:** 3
**significance:** 6

<h3 id="war-story-1-sec-1" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">1.1 Context</h3>

The disk page shows at most five paths that gained bytes over a 30 minute window. A live pass showed swap at +1.00 GiB and a Cursor directory at +18 MB. The small row was noise. The tempting fix was to remember about 30 "candidate" paths so the next window would still have something to compare.

<h3 id="war-story-1-sec-2" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">1.2 Root Cause</h3>

The on-screen list and the measured set had been easy to conflate. The screen is a cut (`top_n`, then a minimum gain). The next comparison needs the previous byte count for every watched path, including paths that missed the cut. A second table of 30 candidates would copy rows that `path_samples` already stores, and it would still miss any directory that was never measured.

<h3 id="war-story-1-sec-3" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">1.3 Key Insight</h3>

<span style="background:#fff3e0;padding:2px 6px">Retention is the sample table. Eligibility is a filter on the ranking.</span> Dropping a path from the screen must not drop its row from the next baseline.

<h3 id="war-story-1-sec-4" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">1.4 Resolution</h3>

space_monitor, `sampler/ranker.py`. Every watch path is still written to `path_samples`. Only the increase list applies the minimum:

```python
gained = int(row["bytes"]) - int(previous["bytes"])
# Zero and negative stays out. Under the minimum stays out of the screen only.
if gained <= 0 or gained < min_increase_bytes:
    continue
```

A gain equal to the minimum is kept. `min_increase_bytes=0` keeps the old behavior. The absolute-size list is not filtered. `tests/test_ranker.py` checks that an 18 MB gain disappears at a 100 MB minimum while a 1 GiB gain remains, and that the older five-row fixture still ranks when the minimum is 0.

<h3 id="war-story-1-sec-5" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">1.5 Takeaway</h3>

When a UI shows a top N of a time series, store the series you will need next period, and apply the cutoff only when building the view.

<h2 id="war-story-2" style="color:#1565c0;margin-top:1.35em;margin-bottom:0.5em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px">2. The sample clock is not the comparison window</h2>

**creation:** 261203-194200
**last_updated:** 261203-194200
**keywords:** design, data model design, sampling, baseline, time window
**difficulty:** 3
**significance:** 6

<h3 id="war-story-2-sec-1" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">2.1 Context</h3>

The disk sampler slept for `period_minutes` and used that same number as the increase baseline: the newest sample at least 30 minutes older. The page then needed two lists. One is the gain since the immediately previous scan. The other is the gain over a configured number of days, default 2.

<h3 id="war-story-2-sec-2" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">2.2 Root Cause</h3>

One integer was doing two jobs. Changing the sleep to match "since last scan" would make every rescan a one-minute window. Changing it to 2 days would make the sampler idle for two days. A short history labeled as "the last 2 days" would also report a few hours of growth under a 2-day title.

<h3 id="war-story-2-sec-3" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">2.3 Key Insight</h3>

<span style="background:#fff3e0;padding:2px 6px">The sample clock and each comparison window are separate inputs.</span> The clock decides when a row is written. Each list chooses its own earlier row.

<h3 id="war-story-2-sec-4" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">2.4 Resolution</h3>

space_monitor, `sampler/run.py`. `period_minutes` only feeds the sleep. The since-last-scan list uses the newest stamp strictly before the new sample. The day list reuses the existing cutoff with `last_specified_period * 24 * 60` minutes.

```python
previous_at = select_previous(stamps, sampled_at)
period_at = select_baseline(stamps, sampled_at, config.last_specified_period * 24 * 60)
```

If no stamp is old enough, that list is empty and the page says so. It does not substitute the oldest sample and call the result 2 days. `tests/test_baseline.py` rejects a 1-day-old stamp for a 2-day window and accepts a stamp 2 days older.

<h3 id="war-story-2-sec-5" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">2.5 Takeaway</h3>

When a dashboard asks for two ranges, keep the collector's interval out of those range calculations, and leave a range blank until the stored history actually covers it.

<h2 id="war-story-3" style="color:#1565c0;margin-top:1.35em;margin-bottom:0.5em;font-weight:650;border-left:4px solid #42a5f5;padding-left:10px">3. The page and the API share one port</h2>

**creation:** 261203-195500
**last_updated:** 261203-195500
**keywords:** design, API design, next.js, port, same origin
**difficulty:** 2
**significance:** 5

<h3 id="war-story-3-sec-1" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">3.1 Context</h3>

The disk page and `GET /api/increases` are both served by one Next.js process. The browser loads the page and then fetches `/api/increases` and `/api/rescan` with no host. The request was to make the UI port and the API port configurable, with uncommon defaults.

<h3 id="war-story-3-sec-2" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">3.2 Root Cause</h3>

A second port looks like two settings, but a relative fetch has nowhere to put a different API port. The browser sends that request to whatever origin served the page. Pointing Next at 47831 and a separate API at another port would 404 the fetch unless the page switched to absolute URLs and the API allowed that origin.

<h3 id="war-story-3-sec-3" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">3.3 Key Insight</h3>

<span style="background:#fff3e0;padding:2px 6px">Relative API calls pin the API to the page's origin.</span> One config value is the whole contract until those URLs become absolute.

<h3 id="war-story-3-sec-4" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">3.4 Resolution</h3>

space_monitor, `configs.yaml`. `web_port: 47831` is read by `app.py` and passed as `npm run dev -- -p 47831` plus `PORT`. Postgres stays on 15432. The first restart still looks at port 3000, because older pid files did not record a port. `tests/test_web_port.py` locks both the command and that fallback.

<h3 id="war-story-3-sec-5" style="color:#00695c;margin-top:1.05em;margin-bottom:0.4em;font-weight:600">3.5 Takeaway</h3>

Before adding an API port setting, check whether the client calls a path or a full URL. A path means the setting is the page port.


