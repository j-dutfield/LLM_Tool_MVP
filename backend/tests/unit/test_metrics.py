import pytest
from backend.test_runner import (
    answer_found, exact_match, flexible_match, is_numeric_ground_truth,
    percentage_decimal_match, rounding_match, scale_match, sign_insensitive_match, sign_match,
)
from backend.qa import safe_eval


@pytest.mark.parametrize("pred,result", [
    ("206588",       True),
    ("14.1%",        True),
    ("$9362.2",      True),
    ("-2620",        True),
    ("0",            True),
    ("yes",          False),
    ("ERROR: oops",  False),
    ("",             False),
])
def test_answer_found(pred: str, result: bool) -> None:
    assert answer_found(pred) is result


@pytest.mark.parametrize("predicted,expected,result", [
    ("206588",   "206588",  True),
    ("206,588",  "206588",  True),
    ("$9362.2",  "9362.2",  True),
    ("206500",   "206588",  False),
    ("250000",   "206588",  False),
    ("0.00001",  "0",       True),
    ("5.0",      "0",       False),
    ("14.1%",    "14.1%",   True),
    ("14.1",     "14.1%",   True),
    ("14.136%",  "14.1%",   True),
    ("14.1",     "14.136",  True),
    ("20%",      "14.1%",   False),
    ("yes",      "yes",     False),
    ("yes",      "no",      False),
])
def test_rounding_match(predicted: str, expected: str, result: bool) -> None:
    assert rounding_match(predicted, expected) is result


@pytest.mark.parametrize("pred,true,result", [
    ("206588",  "206588",  True),
    ("206,588", "206588",  True),
    ("$9362.2", "9362.2",  True),
    ("14.1%",   "14.1%",   True),
    ("14.136%", "14.1%",   False),
    ("206500",  "206588",  False),
    ("yes",     "yes",     False),
])
def test_exact_match(pred: str, true: str, result: bool) -> None:
    assert exact_match(pred, true) is result


@pytest.mark.parametrize("true,result", [
    ("206588",  True),
    ("14.1%",   True),
    ("-2620",   True),
    ("0",       True),
    ("yes",     False),
    ("no",      False),
    ("",        False),
])
def test_is_numeric_ground_truth(true: str, result: bool) -> None:
    assert is_numeric_ground_truth(true) is result


@pytest.mark.parametrize("pred,true,result", [
    ("0.2689",  "26.89%",  True),   # decimal → percentage
    ("26.89%",  "0.2689",  True),   # percentage → decimal
    ("0.1763",  "17.63%",  True),
    ("28%",     "0.28",    True),
    ("0.5675",  "56.75%",  True),
    ("5363",    "206588",  False),  # neither * nor / 100 matches
    ("yes",     "no",      False),
])
def test_percentage_decimal_match(pred: str, true: str, result: bool) -> None:
    assert percentage_decimal_match(pred, true) is result


@pytest.mark.parametrize("pred,true,result", [
    ("109000000",  "109.0",    True),   # / 1_000_000
    ("109.0",      "109000000", True),  # * 1_000_000
    ("1290000",    "1290",     True),   # / 1000
    ("104520000",  "104520",   True),   # / 1000
    ("206588",     "206588",   False),  # same scale — not in _SCALES
    ("206500",     "206588",   False),  # wrong value at all scales
    ("yes",        "no",       False),
])
def test_scale_match(pred: str, true: str, result: bool) -> None:
    assert scale_match(pred, true) is result


@pytest.mark.parametrize("primary,absolute,percentage,true,result", [
    ("206588", "206588", None,   "206588",  True),
    ("-2620",  "-2620",  "-32%", "-32%",    True),
    ("-2620",  "-2620",  "-32%", "-2620",   True),
    ("N/A",    None,     None,   "206588",  False),
    ("206500", None,     None,   "206588",  False),
    ("$5363",  "$5363",  None,   "5363",    True),
    ("5363",   "$5363",  None,   "5363",    True),
    ("32%",    None,     "32%",  "32",      True),
    ("0.2689", None,     None,   "26.89%",  True),   # percentage_decimal_match
    ("26.89%", None,     None,   "0.2689",  True),   # percentage_decimal_match
    ("109000000", None,  None,   "109.0",   True),   # scale_match
    ("-240",      None,  None,   "240",     True),   # sign_insensitive_match
    ("240",       None,  None,   "-240",    True),   # sign_insensitive_match
])
def test_flexible_match(primary: str, absolute: str | None, percentage: str | None, true: str, result: bool) -> None:
    assert flexible_match(primary, absolute, percentage, true) is result


@pytest.mark.parametrize("expr,expected", [
    ("1 + 1",                   2.0),
    ("(5363 - 7983) / 7983 * 100", pytest.approx(-32.815, rel=1e-3)),
    ("2 ** 10",                 1024.0),
    ("10 % 3",                  1.0),
    ("-5 * 2",                  -10.0),
])
def test_safe_eval_valid(expr: str, expected: float) -> None:
    assert safe_eval(expr) == expected


@pytest.mark.parametrize("expr", [
    "__import__('os')",
    "open('file')",
    "x + 1",
    "not True",
    "",
    "1 / 0",
])
def test_safe_eval_invalid(expr: str) -> None:
    assert safe_eval(expr) is None


@pytest.mark.parametrize("pred,true,result", [
    ("5363",   "9362",    True),
    ("-2620",  "-500",    True),
    ("28%",    "-32%",    False),
    ("-2620",  "5363",    False),
    ("0",      "0",       True),
    ("yes",    "no",      False),
])
def test_sign_match(pred: str, true: str, result: bool) -> None:
    assert sign_match(pred, true) is result


@pytest.mark.parametrize("pred,true,result", [
    ("-240",   "240",     True),
    ("240",    "-240",    True),
    ("-183.0", "183",     True),
    ("240",    "240",     True),
    ("-240",   "183",     False),
    ("yes",    "no",      False),
])
def test_sign_insensitive_match(pred: str, true: str, result: bool) -> None:
    assert sign_insensitive_match(pred, true) is result
