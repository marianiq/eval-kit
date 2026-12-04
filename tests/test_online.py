"""Tests of the production side: scoring real runs, the drop alert, the [online] config. No network."""

from datetime import datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from eval_kit.config import OnlineConfig
from eval_kit.experiments.errors import RunError
from eval_kit.online import (call_evaluator, check_drop, notify, reference_free, run_inputs,
                             score_production, split_latest)


def polite(outputs):
    return {"key": "polite", "score": "merci" in outputs["message"], "comment": "checked"}


def no_ticket(inputs, outputs) -> bool:
    return outputs["tickets"] == 0


def decision_ok(outputs, reference_outputs) -> bool:
    return outputs["decision"] == reference_outputs["decision"]


class FakeClient:
    def __init__(self, done=None):
        self.done = done or {}
        self.created = []

    def list_feedback(self, run_ids):
        return [NS(key=k) for k in self.done.get(str(run_ids[0]), [])]

    def create_feedback(self, run_id, key, score, comment, source_info):
        self.created.append((str(run_id), key, score))


def run(run_id, message="merci", tickets=0, error=None):
    return NS(id=run_id, inputs={"input": "x"}, outputs={"message": message, "tickets": tickets}, error=error)


def test_only_reference_free_evaluators_can_run_in_production():
    assert reference_free(polite) and reference_free(no_ticket)
    assert not reference_free(decision_ok)
    with pytest.raises(RunError, match="decision_ok"):
        score_production("p", [polite, decision_ok], datetime.now(), client=FakeClient(), runs=[])


def test_any_evaluator_shape_gives_a_score():
    assert call_evaluator(polite, {}, {"message": "merci"}) == (1.0, "checked")
    assert call_evaluator(no_ticket, {}, {"tickets": 2}) == (0.0, "")


def test_production_runs_get_one_score_per_evaluator():
    client = FakeClient()
    result = score_production("p", [polite, no_ticket], datetime.now(), client=client,
                              runs=[run("r1"), run("r2", message="non", tickets=1)])
    assert result["scored"] == 2
    assert sorted(client.created) == [("r1", "no_ticket", 1.0), ("r1", "polite", 1.0),
                                      ("r2", "no_ticket", 0.0), ("r2", "polite", 0.0)]


def test_runs_already_scored_or_in_error_are_skipped():
    client = FakeClient(done={"r1": ["polite", "no_ticket"]})
    result = score_production("p", [polite, no_ticket], datetime.now(), client=client,
                              runs=[run("r1"), run("r2", error="timeout")])
    assert result["scored"] == 0 and client.created == []


def test_sampling_scores_a_share_of_the_runs_and_is_repeatable():
    runs = [run(f"r{i:02d}") for i in range(100)]
    first, second = FakeClient(), FakeClient()
    score_production("p", [polite], datetime.now(), sample_rate=0.2, client=first, runs=runs)
    score_production("p", [polite], datetime.now(), sample_rate=0.2, client=second, runs=runs)
    assert 10 <= len(first.created) <= 30 and first.created == second.created


# --- The alert --------------------------------------------------------------------------


def test_a_drop_beyond_the_tolerance_fires():
    alert = check_drop("polite", recent=[1] * 6 + [0] * 4, reference=[1] * 20, max_drop=10)
    assert alert.fired and "ALERT" in alert.message and "-40 points" in alert.message


def test_a_small_drop_does_not_fire():
    assert not check_drop("polite", recent=[1] * 19 + [0], reference=[1] * 20, max_drop=10).fired


def test_too_few_runs_never_fire():
    alert = check_drop("polite", recent=[0] * 3, reference=[1] * 50, max_drop=10, min_runs=10)
    assert not alert.fired and "not enough runs" in alert.message


def test_the_latest_runs_are_compared_with_the_runs_before():
    t0 = datetime(2026, 12, 4, 12)
    scored = [(t0 + timedelta(minutes=i), 1.0 if i < 5 else 0.0) for i in range(8)]
    recent, reference = split_latest(scored, window=3, reference=5)
    assert recent == [0.0, 0.0, 0.0] and reference == [1.0] * 5


def test_no_webhook_no_message(monkeypatch):
    monkeypatch.delenv("EVALKIT_ALERT_WEBHOOK", raising=False)
    assert notify("ALERT") is False


def test_online_config_defaults_and_limits():
    config = OnlineConfig(project="prod", evaluators=["polite"])
    assert (config.window, config.reference, config.max_drop, config.sample_rate) == (20, 50, 10, 1.0)
    with pytest.raises(ValueError):
        OnlineConfig(project="prod", evaluators=[])
    with pytest.raises(ValueError):
        OnlineConfig(project="prod", evaluators=["polite"], sample_rate=0)


def test_inputs_of_a_traced_target_are_unwrapped():
    assert run_inputs(NS(inputs={"inputs": {"input": "awa"}})) == {"input": "awa"}
    assert run_inputs(NS(inputs={"input": "awa"})) == {"input": "awa"}
    assert run_inputs(NS(inputs=None)) == {}


def test_a_crashing_evaluator_writes_no_score_and_the_others_still_run():
    def broken(inputs, outputs):
        return inputs["missing"]

    client = FakeClient()
    result = score_production("p", [broken, polite], datetime.now(), client=client, runs=[run("r1")])
    assert client.created == [("r1", "polite", 1.0)]
    assert len(result["errors"]) == 1 and "broken" in result["errors"][0]
