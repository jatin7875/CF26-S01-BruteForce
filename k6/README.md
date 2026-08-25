# CityPulse k6 profiles

These scripts always call the authenticated FastAPI event gateway; they do not write directly to Kafka or PostgreSQL.

- `baseline.js`: 10 VUs by default
- `moderate.js`: 50 VUs by default
- `stress.js`: ramps 100 → 250 → 500 → 1000 VUs; use `SMOKE=true` for local verification
- `spike.js`: abrupt high-load burst
- `duplicate.js`: repeated identical `eventId`
- `scale-out.js`: repeat with different processor counts via `scripts/run_load_test.py --consumers`
- `failure.js`: Police OFFLINE → pending delivery → ONLINE recovery

All profiles use the explicit thresholds `http_req_failed < 1%`, `p95 < 500 ms`, and checks > 99%. A threshold failure produces a non-zero k6 exit code and is retained as evidence by the runner.
