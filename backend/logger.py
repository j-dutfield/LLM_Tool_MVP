import json
from datetime import datetime, timezone
from pathlib import Path

_LOGS_DIR = Path("logs")
_REQUESTS_LOG = _LOGS_DIR / "requests.jsonl"
_TEST_RUNS_LOG = _LOGS_DIR / "test_runs.jsonl"

# Sonnet 4 pricing (per million tokens)
_INPUT_COST_PER_M = 3.00
_OUTPUT_COST_PER_M = 15.00


def _append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def log_request(record: dict) -> None:
    _append(_REQUESTS_LOG, {"timestamp": datetime.now(timezone.utc).isoformat(), **record})


def log_test_run(record: dict) -> None:
    _append(_TEST_RUNS_LOG, {"timestamp": datetime.now(timezone.utc).isoformat(), **record})


def read_test_runs() -> list[dict]:
    if not _TEST_RUNS_LOG.exists():
        return []
    with _TEST_RUNS_LOG.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def calculate_cost(input_tokens: int, output_tokens: int) -> float:
    input_cost = (input_tokens / 1_000_000) * _INPUT_COST_PER_M
    output_cost = (output_tokens / 1_000_000) * _OUTPUT_COST_PER_M
    return round(input_cost + output_cost, 6)


def sum_tokens_for_sessions(session_ids: list[str]) -> tuple[int, int]:
    if not _REQUESTS_LOG.exists():
        return 0, 0
    id_set = set(session_ids)
    total_in, total_out = 0, 0
    with _REQUESTS_LOG.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("session_id") in id_set:
                total_in += record.get("input_tokens", 0)
                total_out += record.get("output_tokens", 0)
    return total_in, total_out
