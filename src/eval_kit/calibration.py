"""Calibrate an LLM judge: run its evaluator on human-labelled items and measure agreement.

Principle P4: a judge may block a merge only once it agrees with a human beyond
chance (kappa >= 0.6) and we are sure of it (lower bound of the 95% CI >= 0.4).
"""

import csv
import inspect
from dataclasses import dataclass
from pathlib import Path

from eval_kit.stats import judge_may_block, kappa_ci

LABELS = {"OK": True, "KO": False}
NOT_OUTPUTS = ("id", "input", "human")   # every other column is part of the agent's output


class CalibrationError(Exception):
    """The labelled file cannot be used for calibration."""


def _cell(value: str):
    """Turn a CSV cell into a value: empty -> None, a number -> float, else the text."""
    if value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return value


def read_labels(path: str | Path) -> list[dict]:
    """Read a human-labelled CSV: one row per item, human column OK or KO.

    Args:
        path: CSV with columns id, input, human and the agent's output fields.

    Returns:
        One dict per row: id, inputs {"input": ...}, outputs {...}, human (bool).

    Raises:
        CalibrationError: naming the first row without a valid OK/KO label.
    """
    rows = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            label = row["human"].strip().upper()
            if label not in LABELS:
                raise CalibrationError(f"row {row['id']}: human label must be OK or KO, got {row['human']!r}")
            rows.append({
                "id": row["id"],
                "inputs": {"input": row["input"]},
                "outputs": {k: _cell(v) for k, v in row.items() if k not in NOT_OUTPUTS},
                "human": LABELS[label],
            })
    return rows


def evaluator_verdict(evaluator, row: dict) -> tuple[bool, str]:
    """Run one evaluator on one labelled item, whatever its signature and return type.

    Args:
        evaluator: A project evaluator, e.g. message_conforme(outputs) or
            aucun_ticket_non_demande(inputs, outputs).
        row: One item from read_labels.

    Returns:
        (passed, comment): passed is True when the score is 1; comment is the
        judge's reason, or "" when the evaluator returns a plain bool.
    """
    params = inspect.signature(evaluator).parameters
    kwargs = {}
    if "inputs" in params:
        kwargs["inputs"] = row["inputs"]
    if "outputs" in params:
            kwargs["outputs"] = row["outputs"]
    result = evaluator(**kwargs)
    if isinstance(result, dict):
        return result["score"] == 1, result.get("comment", "")
    return result == 1, ""


@dataclass(frozen=True)
class CalibrationResult:
    """Agreement between a judge and the human labels.

    Attributes:
        n: Number of labelled items.
        kappa, low, high: Cohen's kappa and its 95% bootstrap interval.
        may_block: Principle P4 verdict.
        both_ok, both_ko, judge_ok_human_ko, judge_ko_human_ok: The four cells.
        disagreements: Items where judge and human differ, with the judge's reason.
    """

    n: int
    kappa: float | None
    low: float | None
    high: float | None
    may_block: bool
    both_ok: int
    both_ko: int
    judge_ok_human_ko: int
    judge_ko_human_ok: int
    disagreements: list[dict]


def calibrate(evaluator, rows: list[dict]) -> CalibrationResult:
    """Run the evaluator on every labelled item and compare with the human.

    Args:
        evaluator: The project evaluator that wraps the judge.
        rows: Items from read_labels.

    Returns:
        Kappa, its interval, the P4 verdict, the four cells and the disagreements.
    """
    judge, human, disagreements = [], [], []
    for row in rows:
        passed, comment = evaluator_verdict(evaluator, row)
        judge.append(passed)
        human.append(row["human"])
        if passed != row["human"]:
            disagreements.append({"id": row["id"], "human": row["human"], "judge": passed, "comment": comment})
    kappa, low, high = kappa_ci(judge, human)
    pairs = list(zip(judge, human))
    return CalibrationResult(
        n=len(rows), kappa=kappa, low=low, high=high, may_block=judge_may_block(kappa, low),
        both_ok=pairs.count((True, True)),
        both_ko=pairs.count((False, False)),
        judge_ok_human_ko=pairs.count((True, False)),                        #          sur le modèle de both_ok
        judge_ko_human_ok=pairs.count((False, True)),
        disagreements=disagreements,
    )
