# Space monitor

One page shows the gain since the previous scan, the gain over `last_specified_period` days, then the largest absolute sizes. The page refetches every 60 seconds. The sampler sleeps for `period_minutes`.

The Rescan button runs one sample immediately. Since last scan then uses the sample just before that one.

`min_increase_mb` (default 100) applies to both increase lists. A gain under that size is left off the screen and still stored. Set it to 0 to keep every positive gain.

**Biggest Increase Since Last Scan** compares the latest sample with the sample just before it.

**Biggest Increase In the Last 2 Days** uses `last_specified_period` (default 2, unit days). That list stays empty until a stored sample is that many days older than the latest one. `period_minutes` is only how often the sampler sleeps.

## Run

One entry point starts Postgres if it is stopped, then the sampler and the page. Run it again to restart those two processes. Postgres stays up, because that container is shared.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd web && npm install && cd ..
python app.py
```

Open http://localhost:47831. That port is `web_port` in `configs.yaml`. The page and the API share it.

```bash
python app.py restart
python app.py stop
```

`stop` stops the sampler and the page. It does not stop Postgres. The database `space_monitor` is created on the first sample. Default login is `postgres` / `postgres` on port `15432`.
