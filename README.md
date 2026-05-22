# ConvFinQA QA Tool

A multi-turn conversational QA system for financial reports. Ask natural-language questions against SEC-style financial documents from the [ConvFinQA](https://github.com/czyssrs/ConvFinQA) dataset and single-number answers, read from the report or calculated.

![Alt text](images/Frontend.png)

## Architecture

```text
browser  →  React frontend (Vite, port 5173)
                ↓
         FastAPI backend (port 8080)
                ↓
         Claude API (claude-sonnet-4-20250514)
```

The backend injects the full document context (pre-text, table, post-text) into each request. All arithmetic is performed via a `calculate` tool. Answers are always returned via a `submit_answer` tool, never as plain text.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- An Anthropic API key

## Quickstart

```bash
# 1. Clone the repo
git clone <repo-url>
cd j-dutfield

# 2. Add your API key
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env

# 3. Start both services
docker compose up --build

# 4. Open the app
#    Frontend: http://localhost:5173
#    API docs: http://localhost:8080/docs
```

To stop:

```bash
docker compose down
```

## Running without Docker

### Backend

```bash
.venv\Scripts\activate
pip install -e . --break-system-packages
uvicorn backend.main:app --reload --port 8080
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Running tests

```bash
pytest backend/tests/ -v
```

Tests mock the Claude API — no API key required.

## Project structure

```text
backend/
  main.py         — FastAPI routes (/records, /qa, /metrics/latest)
  qa.py           — Claude API prompt logic and conversation history
  test_runner.py  — Batch QA runner and accuracy metrics
  logger.py       — JSONL request/run logging
  models.py       — Pydantic models for dataset schema and API contracts
frontend/src/
  App.jsx         — Root component, session management, state
  api/client.js   — All fetch calls (never fetch directly in components)
  components/     — StatsBar, DocumentViewer, TableDisplay, AnswerBox, ErrorBanner
  hooks/          — useSession (UUID-based session management)
data/
  convfinqa_dataset.json  — ConvFinQA dataset
logs/
  requests.jsonl  — Per-request log (gitignored)
  test_runs.jsonl — Batch test run results (gitignored)
```

## Environment variables

| Variable              | Required | Description                                        |
|-----------------------|----------|----------------------------------------------------|
| `ANTHROPIC_API_KEY`   | Yes      | Anthropic API key — set in `.env` at project root  |
