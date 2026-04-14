# Memory Center (Enterprise Edition)

Production-grade SaaS Memory OS built with FastAPI + MySQL + PostgreSQL/pgvector + Celery.

## What This System Implements

- Memory extraction using a small LLM
- Memory deduplication with vector similarity
- Memory compression pipeline: `event -> pattern -> profile`
- Temporal decay scoring:
  - `decay_score = exp(-lambda * time_diff)`
  - `final_score = similarity * importance_score * decay_score`
- Behavior modeling as background jobs to generate user traits
- Two memory layers only:
  - `global` (user-level)
  - `task` (task workspace)

## Architecture

Three abstraction levels are implemented:

1. `Memory Event` (raw, short-lived)
2. `Memory Pattern` (compressed repeated behavior)
3. `Memory Profile` (stable long-term traits)

Flow:

- Write:
  - `input -> MemoryAgent.extract -> dedupe -> store event -> compress to pattern -> promote to profile`
- Query:
  - `query embed -> retrieve profile/pattern/event -> decay -> rank`

## Tech Stack

- Python 3.11+
- FastAPI
- SQLAlchemy Async + MySQL
- asyncpg + pgvector
- httpx
- Celery + Redis

## Project Structure

```text
app/
  api/
  core/
  db/
  integrations/
  memory_engine/
  models/
  schemas/
  services/
  workers/
sql/
```

## Setup

1. Install dependencies:

```bash
uv sync
```

2. Configure environment:

```bash
cp .env.example .env
```

3. Start API:

```bash
uv run uvicorn app.main:app --reload
```

4. Start worker:

```bash
uv run celery -A app.workers.celery_app.celery_app worker -l info
```

## API

- `POST /tasks`
- `POST /memory/write`
- `POST /memory/query`

Auth is AK/SK HMAC with headers:

- `X-Access-Key`
- `X-Timestamp` (unix seconds)
- `X-Signature = HMAC_SHA256(secret, f"{timestamp}.{raw_body}")`

## Example Usage

### Create task

```json
POST /tasks
{
  "tenant_id": "00000000-0000-0000-0000-000000000001",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "title": "fat-loss-plan",
  "status": "active"
}
```

### Write memory

```json
POST /memory/write
{
  "tenant_id": "00000000-0000-0000-0000-000000000001",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "task_id": "11111111-1111-1111-1111-111111111111",
  "layer": "task",
  "text": "I eat chicken breast daily while cutting fat"
}
```

This creates an event, deduplicates against existing memories, and may produce:

- Pattern: `"high protein diet behavior"`
- Profile: `"health-conscious"`

### Query memory

```json
POST /memory/query
{
  "tenant_id": "00000000-0000-0000-0000-000000000001",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "task_id": "11111111-1111-1111-1111-111111111111",
  "layer": "task",
  "query": "what diet does user follow",
  "top_k": 10
}
```

## Core Modules

- `MemoryAgent`
  - `extract()`
  - `summarize()`
  - `classify()`
- `MemoryCompressor`
  - `cluster_events()`
  - `generate_patterns()`
  - `promote_to_profile()`
- `DecayEngine`
  - `compute_decay()`
- `BehaviorModeler`
  - `build_user_traits()`

## Notes

- Small model is integrated via HTTP APIs (`/v1/chat/completions`, `/v1/embeddings`).
- Fallback logic is included to keep service available if model endpoint is down.
- SQL bootstrap scripts are in `sql/`.

