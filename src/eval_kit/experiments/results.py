"""Read the scores of a LangSmith experiment, grouped by evaluator and by scenario."""

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from collections.abc import Callable, Iterable

from langsmith import Client

from eval_kit.experiments.errors import RunError

# {evaluator: {scenario id: [score of each repetition]}}
Scores = dict[str, dict[str, list[float]]]

# {"tokens" | "cost" | "latency": {scenario id: [value of each repetition]}}
Usage = dict[str, dict[str, list[float]]]

# Usage metric -> attribute of a LangSmith run.
USAGE_FIELDS = {"tokens": "total_tokens", "cost": "total_cost", "latency": "latency_seconds"}


async def _fetch_runs(experiment: str) -> list:
    """Query every root run of an experiment with the runs.query API.

    Args:
        experiment: Name of the LangSmith experiment.

    Returns:
        The root runs, with their example id, feedback stats and usage (tokens
        and cost summed over the whole trace, latency of the root run).
    """
    client = Client()
    project = client.read_project(project_name=experiment)
    return [
        run
        async for run in client.runs.query(
            project_ids=[str(project.id)],
            is_root=True,
            # Without min_start_time, runs.query only returns the last 24 hours:
            # an experiment older than a day would look empty.
            min_start_time=project.start_time,
            selects=["ID", "REFERENCE_EXAMPLE_ID", "FEEDBACK_STATS",
                     "TOTAL_TOKENS", "TOTAL_COST", "LATENCY_SECONDS"],
            # Tokens and cost live on the model calls inside the trace: without
            # this, the root run reports none.
            include_subtree_usage=True,
        )
    ]


def fetch_runs(experiment: str) -> list:
    """Return the root runs of an experiment, with their example id and feedback stats.

    Args:
        experiment: Name of the LangSmith experiment.

    Returns:
        The root runs of the experiment (one per example and repetition).
    """
    return asyncio.run(_fetch_runs(experiment))


def group_scores(runs) -> Scores:
    """Group the scores of an experiment by evaluator, then by scenario.

    Args:
        runs: Root runs returned by fetch_runs (reference_example_id, feedback_stats).

    Returns:
        {evaluator: {example_id: [score of each repetition]}}. Runs without a
        scenario or without feedback are skipped, and an evaluator error leaves
        the score missing (the gate then fails closed) instead of counting it as 0.
    """
    grouped = defaultdict(lambda: defaultdict(list))
    for run in runs:
        if run.reference_example_id is None:
            continue
        example = str(run.reference_example_id)
        for evaluator, stats in (run.feedback_stats or {}).items():
            if stats.avg is None:  # evaluator crashed: missing score, not a 0
                continue
            grouped[evaluator][example].append(stats.avg)
    # Plain dicts: a defaultdict would silently create empty entries when read.
    return {evaluator: dict(by_example) for evaluator, by_example in grouped.items()}


def group_usage(runs) -> Usage:
    """Group the tokens, cost and latency of an experiment's runs by scenario.

    Args:
        runs: Root runs returned by fetch_runs.

    Returns:
        {"tokens" | "cost" | "latency": {example_id: [value of each run]}}. A run
        without a value (no pricing for the model, tracing off) is skipped, and a
        metric no run has is left out.
    """
    grouped = defaultdict(lambda: defaultdict(list))
    for run in runs:
        if run.reference_example_id is None:
            continue
        for metric, field in USAGE_FIELDS.items():
            value = getattr(run, field, None)
            if value is not None:
                grouped[metric][str(run.reference_example_id)].append(float(value))
    return {metric: dict(by_example) for metric, by_example in grouped.items()}


def experiment_usage(experiment: str) -> Usage:
    """Read the tokens, cost and latency of an experiment, grouped by scenario.

    Args:
        experiment: Name of the LangSmith experiment.

    Returns:
        See group_usage.
    """
    return group_usage(fetch_runs(experiment))


def fetch_feedback(run_ids: list[str], workers: int = 8) -> list:
    """Read every feedback (score) recorded on the given runs, one run per request.

    The feedback itself is the source of truth, read run by run on purpose:
      - the aggregated FEEDBACK_STATS of runs.query missed 4 of the 7 scores of one
        run on 2026-12-04, minutes after they were stored;
      - list_feedback on many runs at once paginates, and scores written in one batch
        share the same timestamp: one page repeated a score and the next skipped one.
    One run holds fewer scores than a page, so a per-run request is never paginated.

    Args:
        run_ids: Ids of the root runs.
        workers: Requests in parallel.

    Returns:
        The feedback objects (key, score, run_id).
    """
    client = Client()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        per_run = pool.map(lambda run_id: list(client.list_feedback(run_ids=[run_id])), run_ids)
    return [f for feedback in per_run for f in feedback]


def group_feedback(runs, feedback) -> Scores:
    """Group feedback scores by evaluator, then by scenario (one score per run).

    Args:
        runs: Root runs (id, reference_example_id).
        feedback: Feedback objects (key, score, run_id), see fetch_feedback.

    Returns:
        {evaluator: {example_id: [score of each run]}}. A feedback without score
        (evaluator error) is skipped: the score is missing, not 0, and the gate
        fails closed. Two scores of one evaluator on one run are averaged.
    """
    example_of = {str(run.id): str(run.reference_example_id) for run in runs
                  if run.reference_example_id is not None}
    per_run = defaultdict(lambda: defaultdict(list))
    for f in feedback:
        run_id = str(f.run_id)
        if f.score is None or run_id not in example_of:
            continue
        per_run[f.key][run_id].append(float(f.score))
    grouped = defaultdict(lambda: defaultdict(list))
    for key, by_run in per_run.items():
        for run_id, values in by_run.items():
            grouped[key][example_of[run_id]].append(sum(values) / len(values))
    return {key: dict(by_example) for key, by_example in grouped.items()}


def experiment_scores(experiment: str) -> Scores:
    """Read and group the scores of an experiment, from the feedback itself.

    Args:
        experiment: Name of the LangSmith experiment.

    Returns:
        {evaluator: {example_id: [scores]}}, see group_feedback.
    """
    runs = fetch_runs(experiment)
    return group_feedback(runs, fetch_feedback([str(run.id) for run in runs]))


def incomplete(scores: Scores, evaluators: Iterable[str], scenarios: Iterable[str],
               repetitions: int) -> list[str]:
    """List the evaluators that do not have every expected score yet.

    LangSmith stores evaluator scores a few seconds after evaluate() returns, so
    an experiment read too early looks partial. A partial read could hide a
    failed run, so nothing is decided until every score is there.

    Args:
        scores: Scores read so far, see group_scores.
        evaluators: Evaluator names that must be complete (the rules of eval.toml).
        scenarios: Ids of every example of the run.
        repetitions: Expected number of scores per example.

    Returns:
        One line per incomplete evaluator; an empty list means complete.
    """
    scenarios = list(scenarios)
    problems = []
    for evaluator in sorted(evaluators):
        by_scenario = scores.get(evaluator, {})
        short = [s for s in scenarios if len(by_scenario.get(s, [])) < repetitions]
        if short:
            problems.append(f"{evaluator}: {len(short)} scenario(s) with fewer than "
                            f"{repetitions} scores")
    return problems


def wait_for_complete_scores(
    experiment: str,
    evaluators: Iterable[str],
    scenarios: Iterable[str],
    repetitions: int,
    *,
    timeout: float = 180.0,
    interval: float = 5.0,
    fetch: Callable[[str], Scores] = experiment_scores,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> Scores:
    """Read an experiment again and again until every expected score is stored.

    Args:
        experiment: Name of the LangSmith experiment.
        evaluators: Evaluator names that must be complete.
        scenarios: Ids of every example of the run.
        repetitions: Expected number of scores per example.
        timeout: Seconds to wait before giving up.
        interval: Seconds between two reads.
        fetch: Reads the scores (replaced by a fake in tests).
        sleep: Waits between reads (replaced in tests).
        clock: Measures the elapsed time (replaced in tests).

    Returns:
        The complete scores.

    Raises:
        RunError: if scores are still missing after `timeout` seconds, e.g. an
            evaluator that crashed on some runs (fail closed).
    """
    evaluators, scenarios = list(evaluators), list(scenarios)
    deadline = clock() + timeout
    while True:
        scores = fetch(experiment)
        problems = incomplete(scores, evaluators, scenarios, repetitions)
        if not problems:
            return scores
        if clock() >= deadline:
            raise RunError(f"experiment {experiment!r} still incomplete after {timeout:g}s: "
                           + "; ".join(problems))
        sleep(interval)
