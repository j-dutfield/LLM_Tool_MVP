import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

import backend.logger as log_module
from backend.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def mock_claude():
    mock_submit = MagicMock(
        stop_reason="tool_use",
        content=[MagicMock(
            type="tool_use",
            id="tool_1",
            name="submit_answer",
            input={"primary_answer": "206588", "absolute_value": "206588", "percentage_value": None},
        )],
        usage=MagicMock(input_tokens=1200, output_tokens=20),
    )
    mock_end = MagicMock(
        stop_reason="end_turn",
        content=[],
        usage=MagicMock(input_tokens=50, output_tokens=5),
    )
    with patch("backend.qa._client.messages.create", side_effect=[mock_submit, mock_end]):
        yield mock_submit


@pytest.fixture
def tmp_logs(tmp_path, monkeypatch):
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    monkeypatch.setattr(log_module, "_LOGS_DIR", logs_dir)
    monkeypatch.setattr(log_module, "_REQUESTS_LOG", logs_dir / "requests.jsonl")
    monkeypatch.setattr(log_module, "_TEST_RUNS_LOG", logs_dir / "test_runs.jsonl")
    return logs_dir
