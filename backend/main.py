import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend import logger, qa, test_runner
from backend.models import (
    ClearResponse,
    Document,
    IngestRequest,
    IngestResponse,
    MetricsResponse,
    QARequest,
    QAResponse,
    RecordsResponse,
    TestRunRequest,
    TestRunResponse,
)

_log = logging.getLogger(__name__)

app = FastAPI(title="ConvFinQA QA Tool")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest) -> IngestResponse:
    try:
        record = qa.load_record(request.record_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Record not found: {request.record_id}")
    logger.log_request({"event": "ingest", "record_id": request.record_id})
    return IngestResponse(
        record_id=record.id,
        num_turns=record.features.num_dialogue_turns,
    )


@app.post("/qa", response_model=QAResponse)
def ask(request: QARequest) -> QAResponse:
    try:
        answer, _, __, turn, *_rest = qa.ask(request.record_id, request.session_id, request.question)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Record not found: {request.record_id}")
    return QAResponse(answer=answer, session_id=request.session_id, turn=turn)


@app.post("/test", response_model=TestRunResponse)
def run_test(request: TestRunRequest) -> TestRunResponse:
    return test_runner.run_tests(request.record_ids, request.sample)


@app.get("/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    return MetricsResponse(runs=logger.read_test_runs())


@app.get("/records", response_model=RecordsResponse)
def list_records() -> RecordsResponse:
    return RecordsResponse(record_ids=qa.list_record_ids(limit=20))


@app.get("/records/{record_id:path}", response_model=Document)
def get_record(record_id: str) -> Document:
    try:
        record = qa.load_record(record_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Record not found: {record_id}")
    return record.doc


@app.post("/qa/clear", response_model=ClearResponse)
def clear_session(session_id: str) -> ClearResponse:
    qa.clear_session(session_id)
    return ClearResponse(status="cleared")


@app.get("/metrics/latest")
def metrics_latest() -> dict:
    runs = logger.read_test_runs()
    return runs[-1] if runs else {}
