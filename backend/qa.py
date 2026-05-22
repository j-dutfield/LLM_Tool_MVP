import ast
import json
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from backend import logger
from backend.models import ConvFinQARecord

load_dotenv()

_DATA_FILE = Path("data/convfinqa_dataset.json")
_MODEL = "claude-sonnet-4-20250514"
_client = anthropic.Anthropic()

_history: dict[str, list[dict[str, str]]] = {}

_TOOLS = [
    {
        "name": "calculate",
        "description": (
            "Use ONLY for arithmetic that cannot be read directly from the table. "
            "Do NOT use for simple lookups — if the answer is directly in the table "
            "call submit_answer immediately. "
            "Use for: subtraction, division, percentage change, ratios, sums of multiple values. "
            "Do NOT use for: reading a single cell value."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reasoning": {
                    "type": "string",
                    "description": "What values you are using and why",
                },
                "expression": {
                    "type": "string",
                    "description": "Valid Python arithmetic expression using only numbers and operators e.g. (5363 - 7983) / 7983 * 100",
                },
            },
            "required": ["reasoning", "expression"],
        },
    },
    {
        "name": "submit_answer",
        "description": (
            "Submit your final answer. Always call this last. "
            "For questions where both absolute and percentage are valid interpretations, provide both. "
            "All answer fields must be numbers only — no words. "
            "Do not include currency symbols ($, £, €, ¥) or words like 'thousand', 'million', 'percent'. "
            "Signs and % are permitted: -2620, 28%, -32%."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "absolute_value": {
                    "type": "string",
                    "description": "The absolute numeric answer e.g. -2620 or 5363. No currency symbols or words. null if not applicable.",
                },
                "percentage_value": {
                    "type": "string",
                    "description": "The percentage answer e.g. -32% or 28%. No currency symbols or words. null if not applicable.",
                },
                "primary_answer": {
                    "type": "string",
                    "description": "The single best answer to the question. Numbers only — no words, no currency symbols. Signs and % permitted: -2620, 28%.",
                },
            },
            "required": ["primary_answer"],
        },
    },
]

_SYSTEM_PROMPT = """\
You are a financial analyst answering questions about financial reports.

RULES:
- Use the calculate tool for ALL arithmetic — never calculate mentally
- Always call submit_answer as your final step
- For difference or change questions, populate both absolute_value and percentage_value in submit_answer where applicable
- primary_answer should be the most direct answer to the question asked
- primary_answer must be a number only — no words or prose
- Do not include currency symbols ($, £, €, ¥) — return the number only e.g. 5363 not $5363
- Do not include words like 'thousand', 'million', 'percent' — use symbols only e.g. 28% not 28 percent
- Signs and % are permitted: -2620, 28%, -32%
- For change from year X to year Y: calculate (year Y value) - (year X value). A decrease must be negative, an increase must be positive.
- Return values exactly as shown in the table. Do not convert units unless explicitly asked. If the table shows 109.0, return 109.0.
- If the answer cannot be determined from the report, submit_answer with primary_answer: N/A
- Always scan the entire table before answering — the relevant row may not be first
- For follow-up questions use the conversation history

WORKFLOW:
1) Read the relevant values from the report
2) If the answer is directly in the table → call submit_answer immediately. Only call calculate if arithmetic is required.
3) If calculation needed → call calculate
4) Call submit_answer with the result
"""

_ALLOWED_NODE_TYPES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.USub,
    ast.UAdd,
)

_WORD_SUFFIXES = (
    " thousand", " million", " billion", " percent", " dollars",
    " Thousand", " Million", " Billion", " Percent", " Dollars",
)
_CURRENCY_SYMBOLS = str.maketrans("", "", "$£€¥")


def _clean_answer(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    for suffix in _WORD_SUFFIXES:
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return cleaned.translate(_CURRENCY_SYMBOLS).replace(',', '').strip()


def safe_eval(expression: str) -> float | None:
    try:
        tree = ast.parse(expression, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, _ALLOWED_NODE_TYPES):
                return None
        return float(eval(compile(tree, "<string>", "eval")))  # noqa: S307
    except Exception:
        return None


def list_record_ids(limit: int = 20) -> list[str]:
    with _DATA_FILE.open(encoding="utf-8") as f:
        dataset = json.load(f)
    ids: list[str] = []
    for split in ("train", "dev", "test"):
        for raw in dataset.get(split, []):
            ids.append(raw["id"])
            if len(ids) >= limit:
                return ids
    return ids


def load_record(record_id: str) -> ConvFinQARecord:
    with _DATA_FILE.open(encoding="utf-8") as f:
        dataset = json.load(f)
    for split in ("train", "dev", "test"):
        for raw in dataset.get(split, []):
            if raw["id"] == record_id:
                return ConvFinQARecord.model_validate(raw)
    raise KeyError(record_id)


def _table_to_keyvalue(table: dict[str, dict[str, float | str | int]]) -> str:
    lines = ["Table values:"]
    for column, rows in table.items():
        for metric, value in rows.items():
            lines.append(f"  {metric} ({column}): {value}")
    return "\n".join(lines)


def ask(record_id: str, session_id: str, question: str) -> tuple[str, str | None, str | None, int, int, int, int]:
    record = load_record(record_id)
    history = _history.setdefault(session_id, [])

    pre_text = record.doc.pre_text
    table = _table_to_keyvalue(record.doc.table)
    post_text = record.doc.post_text
    messages = [
        *history,
        {
            "role": "user",
            "content": f"FINANCIAL REPORT:\n{pre_text}\n\n{table}\n\n{post_text}\n\nQuestion: {question}",
        },
    ]

    primary: str = "N/A"
    absolute: str | None = None
    percentage: str | None = None
    total_input_tokens = 0
    total_output_tokens = 0
    api_calls = 0
    calculate_calls = 0
    submit_answer_calls = 0

    t0 = time.perf_counter()

    while True:
        response = _client.messages.create(
            model=_MODEL,
            max_tokens=1024,
            system=_SYSTEM_PROMPT,
            tools=_TOOLS,
            messages=messages,
        )
        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens
        api_calls += 1
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        tool_results = []
        submitted = False

        for block in response.content:
            if block.type != "tool_use":
                continue
            if block.name == "calculate":
                calculate_calls += 1
                result = safe_eval(block.input["expression"])
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": str(result) if result is not None else "Error: invalid expression",
                })
            elif block.name == "submit_answer":
                submit_answer_calls += 1
                primary = _clean_answer(block.input["primary_answer"]) or "N/A"
                absolute = _clean_answer(block.input.get("absolute_value"))
                percentage = _clean_answer(block.input.get("percentage_value"))
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": "Answer submitted.",
                })
                submitted = True

        if tool_results:
            messages.append({"role": "user", "content": tool_results})

        if submitted:
            break

    elapsed = round(time.perf_counter() - t0, 3)

    ground_truth = None
    try:
        turn_index = len(history) // 2
        ground_truth = record.dialogue.conv_answers[turn_index]
    except (IndexError, AttributeError):
        pass

    logger.log_request({
        "record_id": record_id,
        "session_id": session_id,
        "question": question,
        "primary_answer": primary,
        "absolute_value": absolute,
        "percentage_value": percentage,
        "ground_truth": ground_truth,
        "api_calls": api_calls,
        "calculate_calls": calculate_calls,
        "submit_answer_calls": submit_answer_calls,
        "input_tokens": total_input_tokens,
        "output_tokens": total_output_tokens,
        "cost_usd": logger.calculate_cost(total_input_tokens, total_output_tokens),
        "elapsed_s": elapsed,
    })

    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": f"Answer: {primary} (question: {question})"})

    return primary, absolute, percentage, len(history) // 2, api_calls, calculate_calls, submit_answer_calls


def clear_session(session_id: str) -> None:
    _history.pop(session_id, None)
