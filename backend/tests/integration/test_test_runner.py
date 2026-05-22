from unittest.mock import MagicMock, patch

from backend import test_runner


def test_run_tests_accuracy(tmp_logs):
    with patch("backend.qa.ask", return_value=("206588", "206588", None, 1, 1, 0, 1)), \
         patch("backend.test_runner.rounding_match", return_value=True):
        result = test_runner.run_tests()
    assert result.total > 0
    assert result.accuracy == 1.0
    assert result.correct == result.total - result.excluded_count


def test_log_test_run_called_once(tmp_logs):
    with patch("backend.qa.ask", return_value=("206588", "206588", None, 1, 1, 0, 1)), \
         patch("backend.logger.log_test_run") as mock_log:
        test_runner.run_tests()
    mock_log.assert_called_once()
    logged = mock_log.call_args[0][0]
    assert "run_id" in logged
    assert "accuracy" in logged


def test_record_ids_filter(tmp_logs):
    pairs = test_runner.load_qa_pairs()
    target_id = pairs[0]["record_id"]

    with patch("backend.qa.ask", return_value=("206588", "206588", None, 1, 1, 0, 1)):
        result = test_runner.run_tests(record_ids=[target_id])

    expected_total = sum(1 for p in pairs if p["record_id"] == target_id)
    assert result.total == expected_total
