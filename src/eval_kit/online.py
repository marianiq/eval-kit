"""Production side: score real traffic with the SAME evaluators as the gate, and alert on a drop.

    evalkit online score   reads the recent root runs of a LangSmith tracing project,
                           runs the reference-free evaluators of eval.toml [online]
                           on a sample of them, and stores the scores as feedback
    evalkit online alert   compares the mean score of the latest runs with the runs
                           before them; a drop beyond max_drop points raises the alert
                           (exit code 1, and a webhook message if configured)

Only reference-free evaluators can run in production: there is no expected answer
for a real customer. They are the same Python functions as in CI (design doc,
section 1: one source of truth).
"""

import asyncio
import inspect
import json
import os
import random
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from langsmith import Client

from eval_kit.experiments.errors import RunError


def reference_free(evaluator) -> bool:
    """True when the evaluator needs no reference answer (it can run on production traffic)."""
    return "reference_outputs" not in inspect.signature(evaluator).parameters


def run_inputs(run) -> dict:
    """The inputs of a traced run, as the evaluation target received them.

    A function traced with @traceable whose only parameter is named `inputs` (the
    shape of an evaluation target) is recorded as {"inputs": {...}}: unwrap it.
    """
    inputs = run.inputs or {}
    if set(inputs) == {"inputs"} and isinstance(inputs["inputs"], dict):
        return inputs["inputs"]
    return inputs


def call_evaluator(evaluator, inputs: dict, outputs: dict) -> tuple[float, str]:
    """Run one evaluator on one production run, whatever its signature and return type.

    Returns:
        (score, comment): a bool counts as 1 or 0.
    """
    params = inspect.signature(evaluator).parameters
    kwargs = {name: value for name, value in (("inputs", inputs), ("outputs", outputs)) if name in params}
    result = evaluator(**kwargs)
    if isinstance(result, dict):
        return float(result["score"]), result.get("comment") or ""
    return float(result), ""


async def _recent_runs(project: str, since: datetime) -> list:
    client = Client()
    project_id = str(client.read_project(project_name=project).id)
    return [run async for run in client.runs.query(
        project_ids=[project_id], is_root=True, min_start_time=since,
        selects=["ID", "INPUTS", "OUTPUTS", "START_TIME", "ERROR"])]


def score_production(project: str, evaluators: list, since: datetime, sample_rate: float = 1.0,
                     seed: int = 0, client: Client | None = None, runs: list | None = None) -> dict:
    """Score a sample of the recent production runs and store the scores as feedback.

    A run already scored by an evaluator is skipped, so the job can run every hour.
    A run in error is skipped too (P9: an infra error is not a score).

    Args:
        project: LangSmith tracing project of the production application.
        evaluators: Reference-free evaluator functions.
        since: Oldest run to consider.
        sample_rate: Share of the runs to score (the judge costs money).
        seed: Seed of the sampling, so a rerun picks the same runs.
        client: LangSmith client (a fake one in tests).
        runs: The runs to score (tests); read from LangSmith when None.

    Returns:
        {"runs": runs seen, "scored": runs scored now, "scores": {key: [scores written]},
        "errors": ["evaluator on run: error"]}. An evaluator that crashes on a run
        writes no score (a missing score, never a 0, P9) and the others still run.

    Raises:
        RunError: if an evaluator needs a reference answer.
    """
    needing_reference = [e.__name__ for e in evaluators if not reference_free(e)]
    if needing_reference:
        raise RunError(f"these evaluators need a reference answer, they cannot run in production: "
                       f"{', '.join(needing_reference)}")
    client = client or Client()
    runs = runs if runs is not None else asyncio.run(_recent_runs(project, since))
    rng = random.Random(seed)
    sample = [r for r in sorted(runs, key=lambda r: str(r.id)) if rng.random() < sample_rate]

    written, scored, errors = {}, 0, []
    for run in sample:
        if getattr(run, "error", None) or not run.outputs:
            continue
        done = {f.key for f in client.list_feedback(run_ids=[run.id])}
        todo = [e for e in evaluators if e.__name__ not in done]
        for evaluator in todo:
            try:
                score, comment = call_evaluator(evaluator, run_inputs(run), run.outputs)
            except Exception as e:  # noqa: BLE001 - one broken run must not stop the job
                errors.append(f"{evaluator.__name__} on {run.id}: {type(e).__name__}: {e}")
                continue
            client.create_feedback(run.id, evaluator.__name__, score=score, comment=comment,
                                   source_info={"evaluated_by": "eval-kit online"})
            written.setdefault(evaluator.__name__, []).append(score)
        scored += bool(todo)
    return {"runs": len(runs), "scored": scored, "scores": written, "errors": errors}


@dataclass(frozen=True)
class Alert:
    """Verdict of the drop check.

    Attributes:
        fired: True when the recent mean dropped beyond max_drop points.
        message: One line for a human (and for the webhook).
    """

    fired: bool
    message: str


def check_drop(key: str, recent: list[float], reference: list[float], max_drop: float,
               min_runs: int = 10) -> Alert:
    """Compare the mean score of the latest runs with the runs before them.

    Args:
        key: Evaluator name, for the message.
        recent: Scores of the latest runs.
        reference: Scores of the runs before them.
        max_drop: Tolerated drop, in points (10 = from 95 % to 85 %).
        min_runs: Fewest runs on each side to decide; below, no alert (too noisy).

    Returns:
        The alert verdict.
    """
    if len(recent) < min_runs or len(reference) < min_runs:
        return Alert(False, f"{key}: not enough runs to decide ({len(recent)} recent, "
                            f"{len(reference)} before, {min_runs} needed on each side)")
    now, before = sum(recent) / len(recent), sum(reference) / len(reference)
    drop = (before - now) * 100
    line = f"{key}: {before:.0%} -> {now:.0%} on the last {len(recent)} runs ({-drop:+.0f} points)"
    if drop > max_drop:
        return Alert(True, f"ALERT {line}, beyond the {max_drop:g}-point tolerance")
    return Alert(False, f"ok {line}")


def split_latest(scored_runs: list[tuple[datetime, float]], window: int,
                 reference: int) -> tuple[list[float], list[float]]:
    """Split scored runs into the latest `window` and the `reference` runs before them.

    Args:
        scored_runs: (start time, score) of every scored run, in any order.
        window: Number of latest runs.
        reference: Number of runs before them.

    Returns:
        (recent scores, reference scores), newest first.
    """
    ordered = [score for _, score in sorted(scored_runs, key=lambda pair: pair[0], reverse=True)]
    return ordered[:window], ordered[window:window + reference]


def latest_scores(project: str, key: str, window: int, reference: int,
                  days: int = 7) -> tuple[list[float], list[float]]:
    """Scores of `key` on the latest `window` scored runs, and on the `reference` runs before.

    Windows count runs, not hours: a quiet night and a busy morning weigh the same.

    Args:
        project: LangSmith tracing project.
        key: Evaluator name.
        window: Number of latest scored runs.
        reference: Number of scored runs before them.
        days: How far back to look.

    Returns:
        (recent scores, reference scores), newest first.
    """
    from eval_kit.experiments.results import fetch_feedback

    runs = asyncio.run(_recent_runs(project, datetime.now(timezone.utc) - timedelta(days=days)))
    start = {str(run.id): run.start_time for run in runs}
    scored = [(start[str(f.run_id)], float(f.score)) for f in fetch_feedback(list(start))
              if f.key == key and f.score is not None and str(f.run_id) in start]
    return split_latest(scored, window, reference)


def notify(message: str, url: str | None = None) -> bool:
    """Post the alert to a webhook (Slack-compatible {"text": ...}) if one is configured.

    Args:
        message: The alert line.
        url: Webhook URL; EVALKIT_ALERT_WEBHOOK when None. Nothing is sent without one.

    Returns:
        True if a message was sent.
    """
    url = url or os.getenv("EVALKIT_ALERT_WEBHOOK")
    if not url:
        return False
    request = urllib.request.Request(url, data=json.dumps({"text": message}).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10):
        return True
