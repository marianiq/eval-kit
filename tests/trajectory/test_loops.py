"""Tests of loop detection: repeated identical calls and abnormal length, without penalising legitimate repeats."""

import pytest

from eval_kit.trajectory import END, START, Step, check_loops, evaluate_trajectory

LOOKUP = Step("lookup", {"username": "awa"}, {"purchases": []})
CHECK_DAY1 = Step("check", {"purchase_date": "2026-10-28"}, {"eligible": True})
CHECK_DAY2 = Step("check", {"purchase_date": "2026-10-20"}, {"eligible": True})


def faults(verdicts):
    return [v["reason"] for v in verdicts if not v["valid"]]


def test_a_normal_trajectory_has_no_loop():
    assert faults(check_loops([LOOKUP, CHECK_DAY1, CHECK_DAY2])) == []


def test_two_items_bought_the_same_day_may_share_a_repeated_check():
    # Legitimate: two items, same date, the agent checks the date once per item.
    assert faults(check_loops([LOOKUP, CHECK_DAY1, CHECK_DAY1])) == []


def test_the_same_call_three_times_is_a_loop():
    reasons = faults(check_loops([LOOKUP, LOOKUP, LOOKUP]))
    assert len(reasons) == 1
    assert "lookup" in reasons[0] and "3 times" in reasons[0]


def test_same_tool_with_different_arguments_is_not_a_loop():
    steps = [Step("check", {"purchase_date": f"2026-10-{d:02d}"}, {}) for d in range(1, 8)]
    assert faults(check_loops(steps)) == []


def test_argument_order_does_not_hide_a_loop():
    a = Step("calc", {"unit_price": 10, "quantity": 2}, {})
    b = Step("calc", {"quantity": 2, "unit_price": 10}, {})
    assert faults(check_loops([a, b, a])) != []


def test_a_tool_can_have_its_own_limit():
    steps = [CHECK_DAY1] * 3
    assert faults(check_loops(steps, per_tool={"check": 3})) == []
    assert faults(check_loops(steps + [LOOKUP] * 3, per_tool={"check": 3})) != []


def test_a_too_long_trajectory_is_flagged():
    steps = [Step("check", {"purchase_date": f"2026-10-{d:02d}"}, {}) for d in range(1, 14)]
    reasons = faults(check_loops(steps, max_steps=12))
    assert reasons == ["too many steps: 13 (at most 12)"]


def test_length_is_not_checked_without_a_limit():
    steps = [Step("check", {"purchase_date": f"2026-10-{d:02d}"}, {}) for d in range(1, 30)]
    assert all(v["tool"] != "*length*" for v in check_loops(steps))


@pytest.mark.parametrize("kwargs", [{"max_identical": 0}, {"per_tool": {"check": 0}}, {"max_steps": 0}])
def test_a_limit_below_one_is_refused(kwargs):
    with pytest.raises(ValueError):
        check_loops([LOOKUP], **kwargs)


# --- In the engine: a loop lowers the score but is not a critical fault ---------

TRANSITIONS = {START: ["lookup", END], "lookup": ["lookup", "check", END], "check": ["check", END]}


def test_the_engine_ignores_loops_unless_asked():
    report = evaluate_trajectory([LOOKUP] * 3, TRANSITIONS, {}, {})
    assert report["score"] == 1.0


def test_the_engine_lowers_the_score_of_a_loop_without_failing_it():
    report = evaluate_trajectory([LOOKUP] * 3, TRANSITIONS, {}, {}, loops={"max_identical": 2})
    assert 0 < report["score"] < 1
    assert report["failed"] is False
    assert any("repeated call" in e for e in report["errors"])
