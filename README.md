# LLMOps Dashboard

Full-stack observability dashboard for AI coding tools. Two data sources: reads token usage from OpenCode's local SQLite database, and traces LLM API calls to PostgreSQL with cost tracking.

> **Small self-hosted LLM cost and usage dashboard, no Langfuse, no external SaaS.** It traces calls made through its own `/chat` endpoint (OpenAI) to your PostgreSQL, and reads token usage from OpenCode's local SQLite database. The dashboard loads its data when the page opens; it does not update live.

## Architecture

```
Browser (React + Recharts)
         │
    FastAPI Backend
         │
   ┌─────┴─────┐
   │            │
OpenCode     PostgreSQL
SQLite (RO)  (traces, costs)
```

**OpenCode tab** — reads the local OpenCode SQLite database to show per-model token consumption, daily trends, cache efficiency, and estimated costs across all AI coding sessions.

**LLM Traces tab** — every call through the `/chat` endpoint is logged to PostgreSQL with latency, token counts, and cost. The dashboard shows session summaries, cost breakdowns by model, and an expandable trace explorer.

## Key Features

- Token analytics from OpenCode SQLite (read-only), fetched once when the page opens
- Tracing of this app's own `POST /chat` endpoint (calls OpenAI) to PostgreSQL; no other client or vendor is instrumented
- Cost estimation from a per-model price table (OpenAI, Anthropic, Google and DeepSeek models are table entries only; the app does not call those vendors). A model not in the table is shown as "price unknown" and counted as $0, not given a guessed price
- Session grouping, error rate, and average latency per session and overall (an average, not a distribution)
- Expandable trace explorer with prompt/response previews
- Multi-stage Docker build
- 13 tests: pricing (8), OpenCode SQLite parsing (3), health-check routes (2)

The sample trace data in a fresh install comes from `scripts/seed_traces.py`, which generates random traces; it is not real usage.

## Tech Stack

**Backend:** FastAPI, Python 3.11, asyncpg, httpx, Pydantic

**Frontend:** React 18, TypeScript, Recharts, TailwindCSS, Vite

**Infrastructure:** PostgreSQL 16, Docker (multi-stage), GitHub Actions CI

## Quick Start

### Docker (recommended)

```bash
cp .env.example .env
# Edit .env: set OPENAI_API_KEY, and OPENCODE_PATH to the folder that holds opencode.db

docker compose up --build
```

Dashboard at `http://localhost:8000`. PostgreSQL auto-initializes on first start.

### Seed demo data

```bash
python scripts/seed_traces.py
```

Populates 100 randomly generated traces across 8 sessions spanning 14 days, so the dashboard has something to show without OpenAI calls.

### Local development

```bash
# Backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend && npm install && npm run dev
```

Vite dev server proxies API calls to `localhost:8000`.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Dashboard UI |
| `GET` | `/health` | Health check |
| `GET` | `/opencode/metrics` | Token usage from OpenCode SQLite |
| `GET` | `/opencode/health` | Database availability check |
| `POST` | `/chat` | LLM chat (logs trace to PostgreSQL) |
| `GET` | `/traces/stats` | Overall trace statistics |
| `GET` | `/traces/sessions` | Session summaries |
| `GET` | `/traces/recent` | Recent traces with details |
| `GET` | `/traces/costs` | Cost breakdown by model and day |

## Project Structure

```
├── app/
│   ├── main.py                 # FastAPI app with lifespan (db init/close)
│   ├── db.py                   # asyncpg connection pool + auto-migration
│   ├── models/
│   │   └── pricing.py          # Per-model cost lookup (longest key match)
│   ├── services/
│   │   └── trace_logger.py     # Insert traces to PostgreSQL
│   └── routes/
│       ├── chat.py             # POST /chat — direct httpx to OpenAI, logs trace
│       ├── opencode.py         # GET /opencode/metrics — reads SQLite
│       └── traces.py           # GET /traces/* — query PostgreSQL
├── frontend/
│   └── src/App.tsx             # Dashboard: OpenCode tab + Trace Explorer tab
├── migrations/
│   └── 001_create_traces.sql   # llm_traces schema
├── scripts/
│   └── seed_traces.py          # Demo data seeder
├── tests/                      # 13 tests (pricing, parsing, health routes)
├── docker-compose.yml          # app + PostgreSQL
├── Dockerfile                  # Multi-stage: Node build + Python runtime
└── requirements.txt            # 8 dependencies (no LangChain, no Langfuse)
```

## Design Decisions

**Built-in tracing over Langfuse/external SaaS** — Building the trace store from scratch demonstrates understanding of observability fundamentals: what to capture (latency, tokens, cost, errors), schema design with proper indexes, and efficient SQL aggregation. No external account or API key required beyond OpenAI.

**asyncpg over SQLAlchemy** — For 4 queries and 1 insert, raw asyncpg is more transparent and faster. Shows understanding of connection pools without ORM abstraction.

**httpx over LangChain** — One `httpx.post()` call does what LangChain needed 3 heavyweight packages to do. Reduces dependencies from 12 to 8.

**Cost calculation with substring matching** — The price table has entries for GPT, Claude, Gemini and DeepSeek families. Versioned names match the longest table key they contain (`gpt-4o-mini-2024-07-18` is priced as `gpt-4o-mini`, not `gpt-4o`). A model with no match is reported as unknown.

## Tests

```bash
pytest tests/ -v
```

13 tests covering:
- Model pricing calculation (known, unknown, longest-match, zero tokens)
- OpenCode SQLite parsing (aggregation, empty DB, malformed JSON)
- Two health-check routes (no tests for `/chat` or `/traces/*`)

## License

MIT
