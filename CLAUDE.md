# Financial Report QA Tool

## Project overview
Multi-turn conversational QA system for financial JSON reports.
Claude API, FastAPI backend, React frontend.

## Stack
- Frontend: React + Vite (port 5173) — single page, dark mode
- Backend: FastAPI + Python 3.14 (port 8080)
- LLM: Claude API (claude-sonnet-4-20250514) via anthropic SDK
- Logging: JSONL files in /logs

## Structure
- backend/main.py        — FastAPI routes including /records, /records/{id:path},
                           /qa, /qa/clear, /metrics/latest
- backend/qa.py          — Claude API prompt logic + conversation history
- backend/test_runner.py — batch QA + accuracy metrics
- backend/logger.py      — JSONL logging
- backend/models.py      — Pydantic models for dataset schema and API contracts
- frontend/src/
    App.jsx               — root component, session management, state
    api/client.js         — all fetch calls centralised here
    components/           — StatsBar, DocumentViewer, TableDisplay,
                            AnswerBox, ErrorBanner
    hooks/useSession.js   — session_id UUID generation
- data/convfinqa_dataset.json — ConvFinQA dataset
- logs/                  — requests.jsonl, test_runs.jsonl
- .env                   — ANTHROPIC_API_KEY (gitignored)

## Code style
- Python: use type hints on all functions
- Python: snake_case for variables and functions
- React: functional components only, no class components
- React: useState only — no Redux, no useContext needed
- React: all fetch calls via api/client.js — never fetch directly in components
- All API calls from frontend go through FastAPI — never directly to Claude API
- No Tailwind — plain CSS

## Testing
- pytest for all backend tests
- Mock Claude API with unittest.mock — tests must not require API key
- Test files live in backend/tests/{unit,integration,api}/
- Mock response shape: MagicMock(stop_reason="tool_use",
  content=[MagicMock(type="tool_use", id="tool_1", name="submit_answer",
  input={"primary_answer": "...", "absolute_value": "...",
  "percentage_value": None})],
  usage=MagicMock(input_tokens=N, output_tokens=N))
- Run tests before marking any task complete

## Commands
- Run backend: `uvicorn backend.main:app --reload --port 8080`
- Backend tests: `pytest backend/tests/ -v`
- Install backend deps: `pip install -e . --break-system-packages`
- Frontend dev: `cd frontend && npm run dev`
- Start all services: `docker compose up`
- Start in background: `docker compose up -d`
- Rebuild after changes: `docker compose up --build`
- Stop all services: `docker compose down`
- View logs: `docker compose logs backend` or `docker compose logs frontend`

## Key constraints
- NEVER call Claude API directly from the frontend
- NEVER add vector store or RAG — documents fit in full context injection
- NEVER commit .env or real API keys
- NEVER return answers as plain text from qa.py — always via submit_answer tool
- NEVER do arithmetic mentally in qa.py — always via calculate tool + safe_eval
- NEVER fetch directly in React components — always use api/client.js
- Ground truth comes from conv_answers in dataset — no separate qa_pairs.json
- record_id uses :path parameter in FastAPI to handle slashes in IDs
- Keep CLAUDE.md under 200 lines