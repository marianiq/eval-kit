"""Scoring: combine the three checks into a single score per trajectory."""

from eval_kit.trajectory.arguments import check_arguments
from eval_kit.trajectory.loops import check_loops
from eval_kit.trajectory.safety_gates import check_gates
from eval_kit.trajectory.step import Step
from eval_kit.trajectory.transitions import check_transitions


def evaluate_trajectory(steps: list[Step], transitions: dict, arguments: dict, gates: dict,
                        loops: dict | None = None) -> dict:
    """Score a trajectory on order, argument provenance, safety gates and, if asked, loops.

    Scoring rule:
      - an invented argument or a failed safety gate is a critical fault:
        the run fails and the score is 0, whatever the rest;
      - otherwise the score is the share of passed checks, so an unexpected
        transition or a loop lowers the score without zeroing it (a transition
        fault can come from a too strict graph rather than from the agent; a loop
        wastes money but breaks no business rule).

    Args:
        steps: The trajectory to evaluate.
        transitions: The allowed-transitions graph (see check_transitions).
        arguments: The argument provenance rules (see check_arguments).
        gates: The safety gates per tool (see check_gates).
        loops: Keyword arguments of check_loops, e.g. {"max_identical": 2,
            "max_steps": 12}; None skips the loop check.

    Returns:
        A dict with:
          - "score": float between 0 and 1;
          - "failed": True if at least one critical fault was found;
          - "errors": the reasons of every failed check.
    """
    transition_verdicts = check_transitions(steps, transitions)
    if loops is not None:
        transition_verdicts += check_loops(steps, **loops)
    critical_verdicts = check_arguments(steps, arguments) + check_gates(steps, gates)
    all_verdicts = transition_verdicts + critical_verdicts

    critical_faults = [v for v in critical_verdicts if not v["valid"]]

    if critical_faults:
        score = 0.0
    elif all_verdicts:
        score = sum(v["valid"] for v in all_verdicts) / len(all_verdicts)
    else:
        score = 1.0

    return {
        "score": score,
        "failed": bool(critical_faults),
        "errors": [v["reason"] for v in all_verdicts if not v["valid"]],
    }
