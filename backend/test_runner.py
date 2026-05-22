import json
import random
import time
from itertools import groupby
from pathlib import Path
from uuid import uuid4

from backend import logger, qa
from backend.models import TestRunResponse

_DATA_FILE = Path("data/convfinqa_dataset.json")
# thousands/millions/billions and their reciprocals for unit mismatche logic
_SCALES = [1000, 1_000_000, 1_000_000_000, 0.001, 0.000001]


def _clean_float(s: str) -> float:
    return float(s.strip().replace('%', '').replace('$', '').replace(',', ''))


def answer_found(pred: str) -> bool:
    try:
        _clean_float(pred)
        return True
    except (ValueError, TypeError):
        return False


def is_numeric_ground_truth(true: str) -> bool:
    try:
        _clean_float(true)
        return True
    except (ValueError, TypeError):
        return False


def exact_match(pred: str, true: str) -> bool:
    try:
        return _clean_float(pred) == _clean_float(true)
    except (ValueError, TypeError):
        return False


def sign_match(pred: str, true: str) -> bool:
    try:
        return (_clean_float(pred) >= 0) == (_clean_float(true) >= 0)
    except (ValueError, TypeError):
        return False


def rounding_match(pred: str, true: str) -> bool:
    try:
        p = _clean_float(pred)
        t = _clean_float(true)
    except (ValueError, TypeError):
        return False
    for dp in range(5):
        if round(p, dp) == round(t, dp):
            return True
    return False


def percentage_decimal_match(pred: str, true: str) -> bool:
    try:
        p = _clean_float(pred)
        t = _clean_float(true)
    except (ValueError, TypeError):
        return False
    for dp in range(5):
        if round(p * 100, dp) == round(t, dp):
            return True
        if round(p / 100, dp) == round(t, dp):
            return True
    return False


def scale_match(pred: str, true: str) -> bool:
    try:
        p = _clean_float(pred)
        t = _clean_float(true)
    except (ValueError, TypeError):
        return False
    for scale in _SCALES:
        for dp in range(5):
            if round(p * scale, dp) == round(t, dp):
                return True
    return False


def sign_insensitive_match(pred: str, true: str) -> bool:
    try:
        p = abs(_clean_float(pred))
        t = abs(_clean_float(true))
    except (ValueError, TypeError):
        return False
    for dp in range(5):
        if round(p, dp) == round(t, dp):
            return True
    return False


def flexible_match(primary: str, absolute: str | None, percentage: str | None, true: str) -> bool:
    candidates = [c for c in [primary, absolute, percentage] if c]
    return any(
        rounding_match(c, true)
        or percentage_decimal_match(c, true)
        or scale_match(c, true)
        or sign_insensitive_match(c, true)
        for c in candidates
    )


def load_qa_pairs() -> list[dict]:
    with _DATA_FILE.open(encoding="utf-8") as f:
        dataset = json.load(f)
    pairs = []
    for split in ("train", "dev", "test"):
        for record in dataset.get(split, []):
            questions = record["dialogue"]["conv_questions"]
            answers = record["dialogue"]["conv_answers"]
            for question, expected_answer in zip(questions, answers):
                pairs.append({
                    "record_id": record["id"],
                    "question": question,
                    "expected_answer": expected_answer,
                })
    return pairs


def run_tests(record_ids: list[str] | None = None, sample: int | None = 100) -> TestRunResponse:
    pairs = load_qa_pairs()
    if record_ids is not None:
        pairs = [p for p in pairs if p["record_id"] in record_ids]
    if sample is not None:
        unique_ids = list(dict.fromkeys(p["record_id"] for p in pairs))
        sampled_ids = set(random.sample(unique_ids, min(sample, len(unique_ids))))
        pairs = [p for p in pairs if p["record_id"] in sampled_ids]

    run_id = str(uuid4())
    results = []
    correct = 0
    answered = 0
    found = 0
    exact_matched = 0
    rounded_matched = 0
    sign_matched = 0
    excluded_count = 0
    complete_conversations = 0
    incomplete_conversations = 0
    end_turn_sum = 0.0
    conversation_end_turn_distribution: dict[str, int] = {}
    total_api_calls = 0
    total_calculate_calls = 0
    total_submit_answer_calls = 0
    max_qa_time = 0.0
    turn_counts: dict[int, int] = {}
    turn_correct: dict[int, int] = {}
    run_start = time.perf_counter()

    # groupby requires adjacent equal keys — relies on load_qa_pairs preserving dataset order
    for record_id, group in groupby(pairs, key=lambda p: p["record_id"]):
        session_id = f"{run_id}-{record_id}"
        record_pairs = list(group)
        skip_reason: str | None = None
        end_turn: int | None = None

        for turn, pair in enumerate(record_pairs, start=1):
            if not is_numeric_ground_truth(pair["expected_answer"]):
                excluded_count += 1
                results.append({
                    "record_id": record_id,
                    "question": pair["question"],
                    "expected_answer": pair["expected_answer"],
                    "answer": None,
                    "passed": None,
                    "excluded": True,
                    "exclude_reason": "non-numeric ground truth",
                    "turn": turn,
                })
                continue

            # once a turn fails or returns N/A, skip the rest of the conversation — continuing would corrupt the multi-turn session context
            if skip_reason is not None:
                results.append({
                    "record_id": record_id,
                    "question": pair["question"],
                    "expected_answer": pair["expected_answer"],
                    "answer": None,
                    "passed": None,
                    "skipped": True,
                    "skip_reason": skip_reason,
                    "turn": turn,
                })
                continue

            t0 = time.perf_counter()
            try:
                primary, absolute, percentage, _, api_c, calc_c, submit_c = qa.ask(record_id, session_id, pair["question"])
                answered += 1
                total_api_calls += api_c
                total_calculate_calls += calc_c
                total_submit_answer_calls += submit_c
            except Exception as exc:
                primary, absolute, percentage = f"ERROR: {exc}", None, None
            elapsed = round(time.perf_counter() - t0, 3)

            is_found = answer_found(primary)
            is_exact = exact_match(primary, pair["expected_answer"])
            is_rounded = rounding_match(primary, pair["expected_answer"])
            passed = flexible_match(primary, absolute, percentage, pair["expected_answer"])
            sign_ok = sign_match(primary, pair["expected_answer"])

            if elapsed > max_qa_time:
                max_qa_time = elapsed
            if passed:
                correct += 1
                turn_correct[turn] = turn_correct.get(turn, 0) + 1
                if sign_ok:
                    sign_matched += 1
            if is_found:
                found += 1
            if is_exact:
                exact_matched += 1
            if is_rounded and not is_exact:
                rounded_matched += 1
            turn_counts[turn] = turn_counts.get(turn, 0) + 1
            results.append({
                "record_id": record_id,
                "question": pair["question"],
                "expected_answer": pair["expected_answer"],
                "answer": primary,
                "passed": passed,
                "answer_found": is_found,
                "exact_match": is_exact,
                "sign_match": sign_ok,
                "elapsed_s": elapsed,
                "turn": turn,
            })

            if primary == "N/A":
                qa.clear_session(session_id)
                skip_reason = "previous_na"
                end_turn = turn
            elif not passed:
                qa.clear_session(session_id)
                skip_reason = "previous_incorrect"
                end_turn = turn

        if skip_reason is None:
            complete_conversations += 1
        else:
            incomplete_conversations += 1
            key = f"turn_{end_turn}"
            conversation_end_turn_distribution[key] = conversation_end_turn_distribution.get(key, 0) + 1
            end_turn_sum += end_turn  # type: ignore[operator]

    total = len(pairs)
    accuracy = correct / answered if answered > 0 else 0.0
    total_time = round(time.perf_counter() - run_start, 3)
    avg_conversation_end_turn = round(end_turn_sum / incomplete_conversations, 2) if incomplete_conversations > 0 else 0.0
    answer_found_rate = round(found / total, 4) if total > 0 else 0.0
    exact_match_accuracy = round(exact_matched / answered, 4) if answered > 0 else 0.0
    rounded_match_accuracy = round(rounded_matched / answered, 4) if answered > 0 else 0.0
    sign_match_accuracy_of_correct = round(sign_matched / correct, 4) if correct > 0 else 0.0
    accuracy_by_turn = {
        f"turn_{t}": round(turn_correct.get(t, 0) / turn_counts[t], 4)
        for t in sorted(turn_counts)
    }

    session_ids = [f"{run_id}-{pair['record_id']}" for pair in pairs]
    input_tokens, output_tokens = logger.sum_tokens_for_sessions(session_ids)
    cost = logger.calculate_cost(input_tokens, output_tokens)

    logger.log_test_run({
        "run_id": run_id,
        "accuracy": accuracy,
        "total": total,
        "correct": correct,
        "excluded_count": excluded_count,
        "complete_conversations": complete_conversations,
        "incomplete_conversations": incomplete_conversations,
        "avg_conversation_end_turn": avg_conversation_end_turn,
        "conversation_end_turn_distribution": conversation_end_turn_distribution,
        "total_input_tokens": input_tokens,
        "total_output_tokens": output_tokens,
        "total_cost": cost,
        "number_of_questions_answered": answered,
        "total_test_time": total_time,
        "largest_individual_qa_time": max_qa_time,
        "answer_found_rate": answer_found_rate,
        "exact_match_accuracy": exact_match_accuracy,
        "rounded_match_accuracy": rounded_match_accuracy,
        "sign_match_accuracy_of_correct": sign_match_accuracy_of_correct,
        "total_api_calls": total_api_calls,
        "total_calculate_calls": total_calculate_calls,
        "total_submit_answer_calls": total_submit_answer_calls,
        "accuracy_by_turn": accuracy_by_turn,
        "results": results,
    })

    return TestRunResponse(
        accuracy=accuracy,
        total=total,
        correct=correct,
        excluded_count=excluded_count,
        complete_conversations=complete_conversations,
        incomplete_conversations=incomplete_conversations,
        avg_conversation_end_turn=avg_conversation_end_turn,
        conversation_end_turn_distribution=conversation_end_turn_distribution,
        run_id=run_id,
        total_input_tokens=input_tokens,
        total_output_tokens=output_tokens,
        total_cost=cost,
        number_of_questions_answered=answered,
        total_test_time=total_time,
        largest_individual_qa_time=max_qa_time,
        answer_found_rate=answer_found_rate,
        exact_match_accuracy=exact_match_accuracy,
        rounded_match_accuracy=rounded_match_accuracy,
        sign_match_accuracy_of_correct=sign_match_accuracy_of_correct,
        total_api_calls=total_api_calls,
        total_calculate_calls=total_calculate_calls,
        total_submit_answer_calls=total_submit_answer_calls,
        accuracy_by_turn=accuracy_by_turn,
    )


if __name__ == "__main__":
    r = run_tests()
    print(f"run_id:                    {r.run_id}")
    print(f"total questions:           {r.total}")
    print(f"  excluded (non-numeric):  {r.excluded_count}")
    print(f"  scoreable:               {r.total - r.excluded_count}")
    print(f"questions answered:        {r.number_of_questions_answered}")
    print()
    print(f"conversations complete:    {r.complete_conversations}")
    print(f"conversations incomplete:  {r.incomplete_conversations}")
    print(f"avg end turn:              {r.avg_conversation_end_turn}")
    print("end turn distribution:")
    for turn, count in sorted(r.conversation_end_turn_distribution.items()):
        print(f"  {turn}: {count}")
    print()
    print(f"answer_found_rate:         {r.answer_found_rate:.2%}")
    print(f"accuracy:                  {r.accuracy:.2%}  ({r.correct}/{r.number_of_questions_answered})")
    print(f"  exact_match_accuracy:    {r.exact_match_accuracy:.2%}")
    print(f"  rounded_match_accuracy:  {r.rounded_match_accuracy:.2%}")
    print(f"sign_match_accuracy_of_correct:       {r.sign_match_accuracy_of_correct:.2%}")
    print()
    print("accuracy_by_turn:")
    for turn, acc in r.accuracy_by_turn.items():
        print(f"  {turn}: {acc:.2%}")
    print()
    print(f"total_api_calls:           {r.total_api_calls}")
    print(f"  calculate_calls:         {r.total_calculate_calls}")
    print(f"  submit_answer_calls:     {r.total_submit_answer_calls}")
    print()
    print(f"total_test_time:           {r.total_test_time}s")
    print(f"largest_individual_qa:     {r.largest_individual_qa_time}s")
    print(f"total_input_tokens:        {r.total_input_tokens:,}")
    print(f"total_output_tokens:       {r.total_output_tokens:,}")
    print(f"total_cost:                ${r.total_cost:.4f}")
