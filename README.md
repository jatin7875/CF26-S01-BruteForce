# CityPulse

CityPulse is a smart-city operations console for Nagpur. Phase 3 implements a real event fabric: independent simulators publish through FastAPI to Kafka, a Python consumer persists processed events in PostgreSQL, and the dashboard receives them over WebSocket without refreshing.

The critical path is:

```text
City simulator → FastAPI (202 Accepted) → Kafka → Python consumer
               → PostgreSQL → WebSocket → React operations UI
```

See [backend/README.md](backend/README.md) for setup, simulator commands, API behavior, tests, and troubleshooting.

## Quick start

Use three PowerShell terminals from this directory.

```powershell
# Terminal 1
cd backend
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d postgres kafka
alembic upgrade head
python -m app.db.seed
python scripts/create_topics.py
uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2
Copy-Item .env.example .env.local
npm install
npm run dev
```

```powershell
# Terminal 3
cd backend
.\.venv\Scripts\Activate.ps1
python scripts/run_simulators.py --scenario accident
```

Open `http://localhost:3000`. API documentation is at `http://localhost:8000/docs`, and live dependency health is at `http://localhost:8000/api/health`.
