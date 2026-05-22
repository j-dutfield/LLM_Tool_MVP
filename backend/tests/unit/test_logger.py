from backend import logger


def test_write_then_read(tmp_logs):
    logger.log_test_run({"run_id": "abc", "accuracy": 1.0})
    runs = logger.read_test_runs()
    assert len(runs) == 1
    assert runs[0]["run_id"] == "abc"
    assert runs[0]["accuracy"] == 1.0
    assert "timestamp" in runs[0]


def test_multiple_appends(tmp_logs):
    logger.log_test_run({"run_id": "first"})
    logger.log_test_run({"run_id": "second"})
    runs = logger.read_test_runs()
    assert len(runs) == 2
    assert runs[0]["run_id"] == "first"
    assert runs[1]["run_id"] == "second"


def test_read_missing_file_returns_empty(tmp_logs):
    runs = logger.read_test_runs()
    assert runs == []


def test_sum_tokens_for_sessions(tmp_logs):
    logger.log_request({"session_id": "run-1-rec-a", "input_tokens": 100, "output_tokens": 10})
    logger.log_request({"session_id": "run-1-rec-b", "input_tokens": 200, "output_tokens": 20})
    logger.log_request({"session_id": "run-2-rec-a", "input_tokens": 999, "output_tokens": 999})

    total_in, total_out = logger.sum_tokens_for_sessions(["run-1-rec-a", "run-1-rec-b"])
    assert total_in == 300
    assert total_out == 30


def test_sum_tokens_missing_file_returns_zeros(tmp_logs):
    total_in, total_out = logger.sum_tokens_for_sessions(["any-session"])
    assert total_in == 0
    assert total_out == 0
