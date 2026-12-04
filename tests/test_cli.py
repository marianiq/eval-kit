"""Tests of the command line: exit codes and output, with LangSmith replaced by fakes."""

import pytest

from eval_kit import cli

EVAL_TOML = """
[project]
profile = "rag"
target = "app:target"
evaluators = "app:EVALUATORS"

[dataset]
name = "refund-scenarios"
tag = "v3"

[judge]
model = "gpt-4.1-mini-2025-04-14"

[run]
budget_usd = 2.0

[rules]
secondary = ["message"]

[rules.safety]
no_ticket = "ticket without request"

[rules.primary]
decision = 0
"""
BASELINE = '\n[baseline]\nexperiment = "baseline-exp"\n'

GOOD = {name: {f"ex{i}": [1, 1, 1] for i in range(10)} for name in ("no_ticket", "decision", "message")}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project folder with eval.toml, and LangSmith calls replaced by fakes.

    Returns:
        A function writing eval.toml and setting the candidate scores; it returns
        the path to pass to --config.
    """
    monkeypatch.setattr(cli, "Client", lambda: None)
    monkeypatch.setattr(cli, "run_experiment", lambda config, client: "candidate-exp")

    def setup(toml: str, candidate_scores: dict, usage: dict | None = None) -> str:
        scores = {"baseline-exp": GOOD, "candidate-exp": candidate_scores}
        usage = usage or {"baseline-exp": {}, "candidate-exp": {}}
        monkeypatch.setattr(cli, "experiment_scores", lambda name: scores[name])
        monkeypatch.setattr(cli, "experiment_usage", lambda name: usage[name])
        path = tmp_path / "eval.toml"
        path.write_text(toml, encoding="utf-8")
        return str(path)

    return setup


def test_gate_passes_with_exit_code_0(project, capsys):
    config = project(EVAL_TOML + BASELINE, GOOD)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_PASSED
    assert "GATE PASSED" in capsys.readouterr().out


def test_safety_failure_exits_with_code_1(project, capsys):
    candidate = {**GOOD, "no_ticket": {**GOOD["no_ticket"], "ex0": [1, 0, 1]}}
    config = project(EVAL_TOML + BASELINE, candidate)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_BLOCKED
    out = capsys.readouterr().out
    assert "GATE FAILED" in out and "no_ticket" in out


def test_missing_baseline_exits_with_code_2(project, capsys):
    config = project(EVAL_TOML, GOOD)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_ERROR
    assert "no [baseline]" in capsys.readouterr().err


def test_invalid_config_exits_with_code_2(project, capsys):
    config = project(EVAL_TOML.replace("budget_usd = 2.0", ""), GOOD)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_ERROR
    assert "run.budget_usd" in capsys.readouterr().err


def test_project_folder_becomes_importable(project, monkeypatch):
    import sys
    config = project(EVAL_TOML + BASELINE, GOOD)
    monkeypatch.setattr(sys, "path", list(sys.path))  # restored after the test
    cli.main(["gate", "--config", config])
    assert sys.path[0] == str(cli.Path(config).parent)


def test_run_prints_the_experiment_name(project, capsys):
    config = project(EVAL_TOML, GOOD)
    assert cli.main(["run", "--config", config]) == cli.EXIT_PASSED
    assert "candidate-exp" in capsys.readouterr().out


def test_project_env_file_is_loaded_without_overriding(project, monkeypatch, tmp_path):
    config = project(EVAL_TOML + BASELINE, GOOD)
    (tmp_path / ".env").write_text("EVALKIT_TEST_KEY=from-file\nEVALKIT_TEST_SET=from-file\n")
    monkeypatch.delenv("EVALKIT_TEST_KEY", raising=False)
    monkeypatch.setenv("EVALKIT_TEST_SET", "from-ci-secret")
    cli.main(["gate", "--config", config])
    import os
    assert os.environ["EVALKIT_TEST_KEY"] == "from-file"        # missing: read from .env
    assert os.environ["EVALKIT_TEST_SET"] == "from-ci-secret"   # already set: never overridden
    monkeypatch.delenv("EVALKIT_TEST_KEY")


# ── evalkit calibrate ──────────────────────────────────────────────────────

def labelled_csv(tmp_path, n_repeats: int = 1) -> str:
    """A labels file whose `verdict` column is what the fake judge will answer."""
    human = (["OK"] * 12 + ["KO"] * 5 + ["KO"] * 2 + ["OK"] * 1) * n_repeats
    judge = (["ok"] * 12 + ["ko"] * 5 + ["ok"] * 2 + ["ko"] * 1) * n_repeats
    lines = ["id,input,verdict,human\n"] + [f"m{i:03d},q,{j},{h}\n"
                                            for i, (h, j) in enumerate(zip(human, judge), start=1)]
    path = tmp_path / "labels.csv"
    path.write_text("".join(lines), encoding="utf-8-sig")
    return str(path)


def message(outputs):
    """Fake evaluator wrapping a judge: reads the answer written in the CSV."""
    return {"key": "message", "score": outputs["verdict"] == "ok", "comment": "fake reason"}


def test_calibrate_reports_kappa_and_refuses_blocking_on_20_labels(project, monkeypatch, tmp_path, capsys):
    config = project(EVAL_TOML, GOOD)
    monkeypatch.setattr(cli, "resolve", lambda spec: [message])
    code = cli.main(["calibrate", "--config", config, "--evaluator", "message",
                     "--labels", labelled_csv(tmp_path)])
    out = capsys.readouterr().out
    assert code == cli.EXIT_PASSED
    assert "kappa 0.66" in out
    assert "may NOT block" in out
    assert "m018" in out                       # disagreements are listed


def test_calibrate_allows_blocking_with_enough_labels(project, monkeypatch, tmp_path, capsys):
    config = project(EVAL_TOML, GOOD)
    monkeypatch.setattr(cli, "resolve", lambda spec: [message])
    cli.main(["calibrate", "--config", config, "--evaluator", "message",
              "--labels", labelled_csv(tmp_path, n_repeats=4)])
    assert "may block" in capsys.readouterr().out


def test_calibrate_unknown_evaluator_exits_with_code_2(project, monkeypatch, tmp_path, capsys):
    config = project(EVAL_TOML, GOOD)
    monkeypatch.setattr(cli, "resolve", lambda spec: [message])
    code = cli.main(["calibrate", "--config", config, "--evaluator", "absent",
                     "--labels", labelled_csv(tmp_path)])
    assert code == cli.EXIT_ERROR
    assert "absent" in capsys.readouterr().err


def test_calibrate_unlabelled_file_exits_with_code_2(project, monkeypatch, tmp_path, capsys):
    config = project(EVAL_TOML, GOOD)
    monkeypatch.setattr(cli, "resolve", lambda spec: [message])
    path = tmp_path / "labels.csv"
    path.write_text("id,input,verdict,human\nm001,q,ok,\n", encoding="utf-8-sig")
    code = cli.main(["calibrate", "--config", config, "--evaluator", "message", "--labels", str(path)])
    assert code == cli.EXIT_ERROR
    assert "m001" in capsys.readouterr().err


# --- Costs: [costs] margins on tokens per run (step 8) ------------------------

TOKENS = {"ex1": [1000.0, 1000.0], "ex2": [2000.0, 2000.0]}
DOUBLED = {"ex1": [2000.0, 2100.0], "ex2": [4000.0, 3900.0]}


def test_doubled_tokens_are_reported_without_blocking_when_no_margin(project, capsys):
    usage = {"baseline-exp": {"tokens": TOKENS}, "candidate-exp": {"tokens": DOUBLED}}
    config = project(EVAL_TOML + BASELINE, GOOD, usage)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_PASSED
    assert "tokens:" in capsys.readouterr().out


def test_doubled_tokens_block_beyond_the_costs_margin(project, capsys):
    usage = {"baseline-exp": {"tokens": TOKENS}, "candidate-exp": {"tokens": DOUBLED}}
    config = project(EVAL_TOML + "\n[costs]\ntokens = 50\n" + BASELINE, GOOD, usage)
    assert cli.main(["gate", "--config", config]) == cli.EXIT_BLOCKED
    assert "proven beyond the +50 % margin" in capsys.readouterr().out
