from pydantic import BaseModel


class Document(BaseModel):
    pre_text: str
    post_text: str
    table: dict[str, dict[str, float | str | int]]


class Dialogue(BaseModel):
    conv_questions: list[str]
    conv_answers: list[str]
    turn_program: list[str]
    executed_answers: list[float]
    qa_split: list[bool]


class Features(BaseModel):
    num_dialogue_turns: int
    has_type2_question: bool
    has_duplicate_columns: bool
    has_non_numeric_values: bool


class ConvFinQARecord(BaseModel):
    id: str
    doc: Document
    dialogue: Dialogue
    features: Features


# API schemas

class IngestRequest(BaseModel):
    record_id: str


class IngestResponse(BaseModel):
    record_id: str
    num_turns: int


class QARequest(BaseModel):
    record_id: str
    session_id: str
    question: str


class QAResponse(BaseModel):
    answer: str
    session_id: str
    turn: int


class TestRunRequest(BaseModel):
    record_ids: list[str] | None = None
    sample: int | None = 100


class TestRunResponse(BaseModel):
    accuracy: float
    total: int
    correct: int
    run_id: str
    total_input_tokens: int
    total_output_tokens: int
    total_cost: float
    number_of_questions_answered: int
    total_test_time: float
    largest_individual_qa_time: float
    accuracy_by_turn: dict[str, float]
    answer_found_rate: float
    exact_match_accuracy: float
    rounded_match_accuracy: float
    sign_match_accuracy_of_correct: float
    total_api_calls: int
    total_calculate_calls: int
    total_submit_answer_calls: int
    excluded_count: int
    complete_conversations: int
    incomplete_conversations: int
    avg_conversation_end_turn: float
    conversation_end_turn_distribution: dict[str, int]


class MetricsResponse(BaseModel):
    runs: list[dict]


class RecordsResponse(BaseModel):
    record_ids: list[str]


class ClearResponse(BaseModel):
    status: str
