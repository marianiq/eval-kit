"""Loop check: does the agent call the same tool with the same arguments again and again?

A looping agent costs money and time, and can hit the recursion limit without ever
answering. Two signals, both computed by code (principle P3):
  - repeated calls: the same tool with exactly the same arguments, more times than
    allowed. Some repetitions are legitimate (two items bought the same day share
    one eligibility check), so the limit is a parameter, per tool if needed;
  - trajectory length: more steps than a normal run ever needs.
"""

import json
from collections import Counter

from eval_kit.trajectory.step import Step


def call_signature(step: Step) -> tuple[str, str]:
    """Identify a call by its tool and its exact arguments.

    Arguments are serialised with sorted keys, so {"a": 1, "b": 2} and
    {"b": 2, "a": 1} are the same call.

    Args:
        step: One tool call.

    Returns:
        (tool name, arguments as canonical JSON text).
    """
    return step.tool, json.dumps(step.arguments, sort_keys=True, ensure_ascii=False, default=str)


def check_loops(steps: list[Step], max_identical: int = 2,
                per_tool: dict[str, int] | None = None,
                max_steps: int | None = None) -> list[dict]:
    """Check a trajectory for repeated identical calls and for an abnormal length.

    Example:
        check_loops(steps, max_identical=2, max_steps=12)

    Args:
        steps: The trajectory to check.
        max_identical: How many times the same call (tool + arguments) may appear.
        per_tool: {tool: limit} overriding max_identical for some tools.
        max_steps: Most steps a normal run needs; None disables the length check.

    Returns:
        One verdict per distinct call: a dict with "tool", "arguments", "count",
        "valid" and, when invalid, "reason". Plus one verdict "tool": "*length*"
        when max_steps is given.

    Raises:
        ValueError: if a limit is below 1 (every call would be a loop).
    """
    limits = {"max_identical": max_identical, **(per_tool or {})}
    if max_steps is not None:
        limits["max_steps"] = max_steps
    too_low = {name: value for name, value in limits.items() if value < 1}
    if too_low:
        raise ValueError(f"loop limits must be at least 1, got {too_low}")

    verdicts = []
    for (tool, arguments), count in Counter(call_signature(s) for s in steps).items():
        limit = (per_tool or {}).get(tool, max_identical)
        verdict = {"tool": tool, "arguments": arguments, "count": count, "valid": count <= limit}
        if not verdict["valid"]:
            verdict["reason"] = (f"repeated call: {tool}({arguments}) made {count} times "
                                 f"(at most {limit})")
        verdicts.append(verdict)

    if max_steps is not None:
        verdict = {"tool": "*length*", "arguments": "", "count": len(steps),
                   "valid": len(steps) <= max_steps}
        if not verdict["valid"]:
            verdict["reason"] = f"too many steps: {len(steps)} (at most {max_steps})"
        verdicts.append(verdict)
    return verdicts
