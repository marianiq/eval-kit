"""Tests of `evalkit init` and `evalkit dataset push`: a new project is equipped, nothing paid."""

import importlib
import json
import sys
from types import SimpleNamespace as NS

import pytest

from eval_kit import cli
from eval_kit.config import load_config
from eval_kit.datasets import DatasetError, new_examples, push, read_scenarios, scenario_key
from eval_kit.experiments.runner import check_evaluators, check_judges
from eval_kit.init import PROFILES, InitError, init_project


@pytest.mark.parametrize("profile", PROFILES)
def test_every_profile_gives_a_valid_config_whose_evaluators_match_the_rules(profile, tmp_path, monkeypatch):
    init_project(tmp_path, profile, "demo-scenarios", owner="@marianiq")
    config = load_config(tmp_path / "eval.toml")                 # valid eval.toml
    assert config.project.profile == profile
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop("evaluation", None), sys.modules.pop("evaluation.evaluators", None)
    module = importlib.import_module("evaluation.evaluators")
    check_evaluators(config, module.EVALUATORS)                  # every rule has its evaluator
    check_judges(config, module.EVALUATORS)                      # judges use [judge] model
    assert callable(module.target)
    sys.modules.pop("evaluation", None), sys.modules.pop("evaluation.evaluators", None)


def test_the_ci_and_codeowners_are_written(tmp_path):
    init_project(tmp_path, "agent", "demo", owner="@marianiq")
    workflow = (tmp_path / ".github/workflows/eval-gate.yml").read_text()
    assert "evalkit gate" in workflow and "contents: read" in workflow and "pull_request_target" not in workflow
    assert "/eval.toml @marianiq" in (tmp_path / ".github/CODEOWNERS").read_text()


def test_existing_files_are_never_overwritten_silently(tmp_path):
    (tmp_path / "eval.toml").write_text("mine")
    with pytest.raises(InitError, match="eval.toml"):
        init_project(tmp_path, "rag", "demo")
    assert (tmp_path / "eval.toml").read_text() == "mine"
    assert not (tmp_path / "evaluation").exists()                # nothing written at all


def test_an_unknown_profile_is_refused(tmp_path):
    with pytest.raises(InitError, match="unknown profile"):
        init_project(tmp_path, "voice", "demo")


def test_the_cli_init_prints_the_next_steps(tmp_path, capsys):
    assert cli.main(["init", "--profile", "chat", "--dataset", "demo", "--dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "evalkit dataset push" in out and "no CODEOWNERS" in out


# --- dataset push ---------------------------------------------------------------------


def test_starter_scenarios_with_todo_cannot_be_pushed(tmp_path):
    init_project(tmp_path, "agent", "demo")
    with pytest.raises(DatasetError, match="TODO"):
        read_scenarios(tmp_path / "data/scenarios.json")


def test_the_same_inputs_in_another_order_are_the_same_scenario():
    a = {"input": "awa", "failing_tools": ["b", "a"]}
    b = {"failing_tools": ["a", "b"], "input": "awa"}
    assert scenario_key(a) == scenario_key(b)
    assert scenario_key(a) != scenario_key({"input": "awa"})   # a tool down is another scenario


def test_only_new_scenarios_are_added_in_the_gate_split():
    scenarios = [{"inputs": {"q": "1"}, "outputs": {"a": 1}}, {"inputs": {"q": "2"}}]
    examples = new_examples(scenarios, {scenario_key({"q": "1"})}, "holdout")
    assert examples == [{"inputs": {"q": "2"}, "outputs": {}, "split": "holdout", "metadata": {}}]


class FakeClient:
    """Just enough of the LangSmith client for push()."""

    def __init__(self, existing):
        self.examples = [NS(inputs=i) for i in existing]
        self.created, self.tags = [], []

    def has_dataset(self, dataset_name):
        return True

    def read_dataset(self, dataset_name):
        return NS(id="ds1")

    def list_examples(self, dataset_id):
        return list(self.examples)

    def create_examples(self, dataset_id, examples):
        self.created += examples

    def list_dataset_versions(self, dataset_id, limit):
        return [NS(as_of="2026-12-04T10:00:00")]

    def update_dataset_tag(self, dataset_id, as_of, tag):
        self.tags.append((as_of, tag))


def test_push_adds_new_scenarios_and_tags_the_version(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps([{"inputs": {"q": "1"}}, {"inputs": {"q": "2"}}]))
    client = FakeClient(existing=[{"q": "1"}])
    assert push(path, "demo", "v2", client=client) == (1, 2)
    assert [e["inputs"] for e in client.created] == [{"q": "2"}]
    assert client.tags == [("2026-12-04T10:00:00", "v2")]
