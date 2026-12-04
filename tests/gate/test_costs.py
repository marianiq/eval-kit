"""Tests of the cost comparison of the gate (step 8): fake usage, no network."""

import pytest

from eval_kit.config import CostsConfig, RulesConfig
from eval_kit.experiments.results import group_usage
from eval_kit.gate import check_costs, decide
from eval_kit.stats import bootstrap_ratio_ci

BASE = {"ex1": [1000.0, 1100.0], "ex2": [2000.0, 1900.0], "ex3": [1500.0, 1500.0]}
SAME = {"ex1": [1050.0, 1000.0], "ex2": [1950.0, 2000.0], "ex3": [1500.0, 1450.0]}
DOUBLE = {s: [v * 2 for v in values] for s, values in BASE.items()}


def test_ratio_of_twice_the_cost_is_2():
    ratio, low, high = bootstrap_ratio_ci(BASE, DOUBLE)
    assert ratio == pytest.approx(2.0)
    assert low == pytest.approx(2.0) and high == pytest.approx(2.0)


def test_ratio_needs_common_scenarios_and_a_baseline_above_zero():
    with pytest.raises(ValueError):
        bootstrap_ratio_ci({"a": [1.0]}, {"b": [1.0]})
    with pytest.raises(ValueError):
        bootstrap_ratio_ci({"a": [0.0]}, {"a": [1.0]})


def test_a_prompt_that_doubles_the_tokens_is_reported():
    problems, report = check_costs({"tokens": BASE}, {"tokens": DOUBLE}, None)
    assert problems == []
    assert report[0].startswith("tokens:") and "+100 %" in report[0] and "report only" in report[0]


def test_a_prompt_that_doubles_the_tokens_is_blocked_beyond_the_margin():
    problems, _ = check_costs({"tokens": BASE}, {"tokens": DOUBLE}, CostsConfig(tokens=50))
    assert len(problems) == 1 and "tokens" in problems[0]


def test_a_small_noise_never_blocks():
    problems, _ = check_costs({"tokens": BASE}, {"tokens": SAME}, CostsConfig(tokens=10))
    assert problems == []


def test_an_increase_within_the_margin_does_not_block():
    up_30 = {s: [v * 1.3 for v in values] for s, values in BASE.items()}
    problems, _ = check_costs({"tokens": BASE}, {"tokens": up_30}, CostsConfig(tokens=50))
    assert problems == []


def test_a_margin_without_data_fails_closed():
    problems, _ = check_costs({}, {"tokens": BASE}, CostsConfig(tokens=50))
    assert len(problems) == 1 and "cannot be verified" in problems[0]


def test_a_metric_without_margin_and_without_data_is_silent():
    assert check_costs({}, {}, None) == ([], [])


def test_decide_blocks_on_costs_only_when_asked():
    rules = RulesConfig(safety={"safe": "unsafe"})
    scores = {"safe": {"ex1": [1, 1]}}
    usage_b, usage_c = {"tokens": BASE}, {"tokens": DOUBLE}
    assert decide(rules, scores, scores, baseline_usage=usage_b, candidate_usage=usage_c).passed
    assert not decide(rules, scores, scores, costs=CostsConfig(tokens=50),
                      baseline_usage=usage_b, candidate_usage=usage_c).passed


def test_decide_fails_closed_when_costs_are_set_but_not_measured():
    rules = RulesConfig(safety={"safe": "unsafe"})
    scores = {"safe": {"ex1": [1, 1]}}
    assert not decide(rules, scores, scores, costs=CostsConfig(tokens=50)).passed


def test_usage_is_grouped_by_metric_then_scenario():
    from types import SimpleNamespace as NS
    runs = [NS(reference_example_id="ex1", total_tokens=100, total_cost=0.001, latency_seconds=2.0),
            NS(reference_example_id="ex1", total_tokens=120, total_cost=None, latency_seconds=2.5),
            NS(reference_example_id=None, total_tokens=999, total_cost=1.0, latency_seconds=9.0)]
    assert group_usage(runs) == {"tokens": {"ex1": [100.0, 120.0]}, "cost": {"ex1": [0.001]},
                                 "latency": {"ex1": [2.0, 2.5]}}


def test_costs_config_refuses_a_negative_margin():
    with pytest.raises(ValueError):
        CostsConfig(tokens=-5)
