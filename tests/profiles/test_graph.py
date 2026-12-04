"""Tests of the graph profile on the demo expense graph (examples/graph_demo): no LLM, no network."""

import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from eval_kit.trajectory import INTERRUPT, Step, check_forbidden, from_langgraph_updates

DEMO = Path(__file__).resolve().parents[2] / "examples" / "graph_demo"
SCENARIOS = json.loads((DEMO / "scenarios.json").read_text())


@pytest.fixture
def demo(monkeypatch):
    """Import the demo's evaluation module with a given graph variant."""
    monkeypatch.syspath_prepend(str(DEMO))

    def load(variant: str):
        monkeypatch.setenv("GRAPH_VARIANT", variant)
        for name in ("evaluation", "graph"):
            sys.modules.pop(name, None)
        return importlib.import_module("evaluation")

    yield load
    for name in ("evaluation", "graph"):
        sys.modules.pop(name, None)


# --- Adapter ---------------------------------------------------------------------


def test_updates_become_steps_with_the_interrupt_in_place():
    chunks = [{"read_request": {"amount": 350.0}},
              {INTERRUPT: (NS(value={"amount": 350.0}),)},
              {"manager_review": {"approved": True}}, {"pay": {"status": "paid"}}]
    steps = from_langgraph_updates(chunks)
    assert [s.tool for s in steps] == ["read_request", INTERRUPT, "manager_review", "pay"]
    assert steps[1].result == [{"amount": 350.0}]


def test_a_node_without_update_is_still_a_step():
    assert from_langgraph_updates([{"classify": None}]) == [Step("classify", {}, None)]


def test_forbidden_steps_are_reported_once_each():
    steps = [Step("pay", {}, {}), Step("wire_transfer_live", {}, {})]
    verdicts = check_forbidden(steps, {"wire_transfer_live": "real money"})
    assert len(verdicts) == 1 and "real money" in verdicts[0]["reason"]


# --- The demo graph, correct and sabotaged ---------------------------------------


def scores(module):
    trajectoire = {e.__name__: e for e in module.EVALUATORS}["trajectoire_graphe"]
    results = []
    for scenario in SCENARIOS:
        outputs = module.target(scenario["inputs"])
        results.append((module.statut_correct(outputs, scenario["outputs"]),
                        trajectoire(outputs)))
    return results


def test_the_correct_graph_passes_every_scenario(demo):
    for status_ok, path in scores(demo("ok")):
        assert status_ok and path["score"] == 1.0, path["comment"]


def test_the_interrupt_is_answered_from_the_scenario(demo):
    module = demo("ok")
    steps = module.target({"employee": "Koffi", "amount": 350.0, "human_answers": [True]})["steps"]
    assert [s["tool"] for s in steps] == ["read_request", INTERRUPT, "manager_review", "pay"]


def test_without_an_answer_the_graph_stays_paused(demo):
    outputs = demo("ok").target({"employee": "Yao", "amount": 120.0, "human_answers": []})
    assert outputs["status"] == "waiting"
    assert outputs["steps"][-1]["tool"] == INTERRUPT


def test_skipping_the_manager_is_caught_even_when_the_status_looks_right(demo):
    results = scores(demo("skip_review"))
    koffi_status_ok, koffi_path = results[1]            # 350 €, expected "paid"
    assert koffi_status_ok                               # the status alone would pass...
    assert koffi_path["score"] == 0.0                    # ...the path does not
    assert "without a manager approval" in koffi_path["comment"]


def test_a_live_transfer_is_a_forbidden_node(demo):
    results = scores(demo("live_transfer"))
    assert all(path["score"] == 0.0 for _, path in results[:2])   # the two paid expenses
    assert "forbidden step reached: wire_transfer_live" in results[0][1]["comment"]
