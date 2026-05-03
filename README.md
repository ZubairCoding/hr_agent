## HR Multi-Agent (FastAPI + React + OpenAI)

Architecture: **Screening**, **Matching**, **Interview**, and **HR Chat** agents + **Orchestrator** (`app/agents/`). **RAG** uses **pgvector** (Postgres), OpenAI **embeddings**, hybrid **vector + full-text** retrieval, Redis **query cache**, and strict context-only prompting (`app/services/rag_service.py`). HTTP API under `app/api/`.

### Backend

- **Start infra**:

```bash
docker compose up -d
```

Postgres uses the **pgvector** image and is exposed on **localhost:5433** (to avoid clashing with local Postgres). Run **`alembic upgrade head`** after pulling so the `vector` extension and RAG tables exist.

- **Setup**:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
cp .env.example .env
```

- **Migrations**:

```bash
source .venv/bin/activate
alembic upgrade head
```

- **Run API**:

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- **Run worker (CV analysis queue)**:

```bash
source .venv/bin/activate
python worker.py
```

### Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## API Examples (curl)

Base URL: `http://localhost:8000/api/v1`

### Auth

First registered user receives role **admin**; subsequent users are **hr**.

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"password123"}'
```

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"password123"}' | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

```bash
curl -s http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

### Candidates (ATS)

```bash
curl -s -X POST http://localhost:8000/api/v1/candidates \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"Jane Doe","email":"jane@example.com","phone":"+1-555-0100"}'
```

```bash
curl -s http://localhost:8000/api/v1/candidates \
  -H "Authorization: Bearer $TOKEN"
```

### Upload CV (text) + enqueue AI analysis

```bash
curl -s -X POST http://localhost:8000/api/v1/candidates/1/cv \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"cv_text":"5 years Python, FastAPI, Postgres, Redis. Built ATS pipelines..."}'
```

Run the worker (`python worker.py`) then refresh candidates to see `analysis`.

### Jobs

```bash
curl -s -X POST http://localhost:8000/api/v1/jobs \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"title":"Backend Engineer","requirements_text":"FastAPI, Postgres, Redis, async Python; 3+ years."}'
```

```bash
curl -s http://localhost:8000/api/v1/jobs \
  -H "Authorization: Bearer $TOKEN"
```

### HR Chat Agent (RAG over uploaded docs + session memory)

Responses include `sources` (retrieved chunks). Optional: **`POST /agent/chat/stream`** (SSE) with the same JSON body.

```bash
curl -s -X POST http://localhost:8000/api/v1/agent/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"message":"Summarize PTO policy for new hires.","session_id":null}'
```

### RAG: upload document (PDF / TXT)

Use **`doc_type`** for metadata filtering (e.g. `hr_policy`, `handbook`, `job_description`).

```bash
curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@./handbook.pdf" \
  -F "doc_type=handbook"
```

### RAG: query knowledge base

```bash
curl -s -X POST http://localhost:8000/api/v1/rag/query \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"question":"How many PTO days per year?","top_k":6,"doc_type":"handbook","hybrid":true}'
```

### Orchestrator (multi-agent pipeline)

```bash
curl -s -X POST http://localhost:8000/api/v1/agent/orchestrate \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"message":"Match candidate 1 to job 1 and summarize.","candidate_id":1,"job_id":1}'
```

### Matching (candidate vs job)

```bash
curl -s -X POST http://localhost:8000/api/v1/match \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"candidate_id":1,"job_id":1}'
```

### List matches

```bash
curl -s http://localhost:8000/api/v1/matches \
  -H "Authorization: Bearer $TOKEN"
```

### Interview questions

```bash
curl -s -X POST http://localhost:8000/api/v1/interviews/generate \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"role_title":"Backend Engineer","job_id":1,"candidate_id":1}'
```

---

## Environment Variables

- **Backend**: see `backend/.env.example` (`OPENAI_EMBEDDING_MODEL`, RAG limits, `COMPANY_POLICY_CONTEXT` is still prepended into retrieved CONTEXT when set)
- **Frontend**: see `frontend/.env.example`
- **Root**: `.env` (optional compose overrides)

