"""Tests of score grouping: no network, fake runs only."""

from types import SimpleNamespace as NS

import pytest

from eval_kit.experiments.errors import RunError
from eval_kit.experiments.results import group_feedback, group_scores, incomplete, wait_for_complete_scores


def run(example, **scores):
    """A fake run: an example id and one score per evaluator."""
    return NS(reference_example_id=example,
              feedback_stats={key: NS(avg=value) for key, value in scores.items()})


def test_scores_are_grouped_by_evaluator_then_scenario():
    runs = [run("ex1", decision=1.0, dag=1.0),
            run("ex1", decision=0.0, dag=1.0),
            run("ex2", decision=1.0)]
    assert group_scores(runs) == {
        "decision": {"ex1": [1.0, 0.0], "ex2": [1.0]},
        "dag": {"ex1": [1.0, 1.0]},
    }

def test_run_without_example_is_ignored():
    assert group_scores([run(None, decision=1.0)]) == {}


def test_run_without_feedback_is_ignored():
    assert group_scores([NS(reference_example_id="ex1", feedback_stats=None)]) == {}


def test_evaluator_error_is_not_counted_as_zero():
    # An evaluator that crashed leaves no score: the scenario must look MISSING
    # (the gate then fails closed), never scored 0 (that would blame the agent).
    assert group_scores([run("ex1", decision=None)]) == {}



# ── completeness: never decide on a partial read ───────────────────────────

FULL = {"dag": {"ex1": [1, 1, 1], "ex2": [1, 1, 1]}}
PARTIAL = {"dag": {"ex1": [1, 1, 1], "ex2": [1]}}   # 2 scores of ex2 not stored yet


def test_complete_scores_have_no_problem():
    assert incomplete(FULL, ["dag"], ["ex1", "ex2"], 3) == []


def test_missing_runs_are_reported():
    assert incomplete(PARTIAL, ["dag"], ["ex1", "ex2"], 3) == ["dag: 1 scenario(s) with fewer than 3 scores"]


def test_missing_evaluator_is_reported_as_incomplete():
    assert incomplete({}, ["dag"], ["ex1"], 3) == ["dag: 1 scenario(s) with fewer than 3 scores"]


class FakeTime:
    """A clock that only moves when sleep() is called."""

    def __init__(self):
        self.now = 0.0
        self.sleeps = 0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        self.sleeps += 1


def test_wait_returns_once_the_scores_are_complete():
    reads = iter([PARTIAL, PARTIAL, FULL])
    fake = FakeTime()
    scores = wait_for_complete_scores("exp", ["dag"], ["ex1", "ex2"], 3,
                                      fetch=lambda name: next(reads),
                                      sleep=fake.sleep, clock=fake.clock)
    assert scores == FULL
    assert fake.sleeps == 2


def test_wait_gives_up_after_the_timeout():
    fake = FakeTime()
    with pytest.raises(RunError, match="still incomplete after 20s"):
        wait_for_complete_scores("exp", ["dag"], ["ex1", "ex2"], 3, timeout=20, interval=5,
                                 fetch=lambda name: PARTIAL, sleep=fake.sleep, clock=fake.clock)


# --- Scores read from the feedback itself (the aggregated stats can lag) -------------


def feedback(run_id, key, score):
    return NS(run_id=run_id, key=key, score=score)


def test_feedback_is_grouped_by_evaluator_then_scenario():
    runs = [NS(id="r1", reference_example_id="ex1"), NS(id="r2", reference_example_id="ex1"),
            NS(id="r3", reference_example_id="ex2")]
    fb = [feedback("r1", "decision", 1.0), feedback("r2", "decision", 0.0),
          feedback("r3", "decision", True), feedback("r1", "dag", 0.5)]
    assert group_feedback(runs, fb) == {"decision": {"ex1": [1.0, 0.0], "ex2": [1.0]},
                                        "dag": {"ex1": [0.5]}}


def test_feedback_without_score_or_outside_the_experiment_is_skipped():
    runs = [NS(id="r1", reference_example_id="ex1"), NS(id="r2", reference_example_id=None)]
    fb = [feedback("r1", "decision", None), feedback("r2", "decision", 1.0),
          feedback("other", "decision", 1.0)]
    assert group_feedback(runs, fb) == {}


def test_two_scores_of_one_evaluator_on_one_run_count_once():
    runs = [NS(id="r1", reference_example_id="ex1")]
    fb = [feedback("r1", "decision", 1.0), feedback("r1", "decision", 0.0)]
    assert group_feedback(runs, fb) == {"decision": {"ex1": [0.5]}}
