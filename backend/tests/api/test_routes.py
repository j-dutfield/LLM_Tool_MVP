from unittest.mock import patch

from backend.models import (
    ConvFinQARecord,
    Dialogue,
    Document,
    Features,
    TestRunResponse as RunResponse,
)

_RECORD_ID = "test-record-1"


def _fake_record() -> ConvFinQARecord:
    return ConvFinQARecord(
        id=_RECORD_ID,
        doc=Document(pre_text="pre", post_text="post", table={}),
        dialogue=Dialogue(
            conv_questions=["q1"],
            conv_answers=["a1"],
            turn_program=["p1"],
            executed_answers=[1.0],
            qa_split=[False],
        ),
        features=Features(
            num_dialogue_turns=1,
            has_type2_question=False,
            has_duplicate_columns=False,
            has_non_numeric_values=False,
        ),
    )


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ingest_happy_path(client, tmp_logs):
    with patch("backend.qa.load_record", return_value=_fake_record()):
        response = client.post("/ingest", json={"record_id": _RECORD_ID})
    assert response.status_code == 200
    data = response.json()
    assert data["record_id"] == _RECORD_ID
    assert data["num_turns"] == 1


def test_ingest_unknown_record(client, tmp_logs):
    with patch("backend.qa.load_record", side_effect=KeyError("bad-id")):
        response = client.post("/ingest", json={"record_id": "bad-id"})
    assert response.status_code == 404


def test_ingest_missing_field(client):
    response = client.post("/ingest", json={})
    assert response.status_code == 422


def test_qa_happy_path(client, tmp_logs):
    with patch("backend.qa.ask", return_value=("206588", "206588", None, 1, 1, 0, 1)):
        response = client.post("/qa", json={
            "record_id": _RECORD_ID,
            "session_id": "sess-1",
            "question": "what is the net cash?",
        })
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "206588"
    assert data["session_id"] == "sess-1"
    assert data["turn"] == 1


def test_qa_unknown_record(client, tmp_logs):
    with patch("backend.qa.ask", side_effect=KeyError("bad-id")):
        response = client.post("/qa", json={
            "record_id": "bad-id",
            "session_id": "sess-1",
            "question": "q",
        })
    assert response.status_code == 404


def test_qa_missing_field(client):
    response = client.post("/qa", json={"record_id": _RECORD_ID})
    assert response.status_code == 422


def test_test_run_happy_path(client, tmp_logs):
    fake = RunResponse(accuracy=1.0, total=5, correct=5, run_id="run-1",
                       total_input_tokens=1000, total_output_tokens=50, total_cost=0.00375,
                       number_of_questions_answered=5, total_test_time=12.5,
                       largest_individual_qa_time=3.2,
                       answer_found_rate=0.95, exact_match_accuracy=0.7, rounded_match_accuracy=0.15,
                       sign_match_accuracy_of_correct=0.95, total_api_calls=5, total_calculate_calls=3,
                       total_submit_answer_calls=5, excluded_count=0, complete_conversations=3,
                       incomplete_conversations=2, avg_conversation_end_turn=1.5,
                       conversation_end_turn_distribution={"turn_1": 2},
                       accuracy_by_turn={"turn_1": 1.0, "turn_2": 1.0})
    with patch("backend.test_runner.run_tests", return_value=fake):
        response = client.post("/test", json={})
    assert response.status_code == 200
    data = response.json()
    assert data["accuracy"] == 1.0
    assert data["run_id"] == "run-1"


def test_metrics_happy_path(client, tmp_logs):
    with patch("backend.logger.read_test_runs", return_value=[{"run_id": "r1", "accuracy": 0.9}]):
        response = client.get("/metrics")
    assert response.status_code == 200
    data = response.json()
    assert len(data["runs"]) == 1
    assert data["runs"][0]["run_id"] == "r1"
