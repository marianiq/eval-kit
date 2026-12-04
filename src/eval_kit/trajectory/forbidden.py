"""Forbidden check: did the run reach a node or a tool that must never run in evaluation?

Some steps have real effects (a live bank transfer, an e-mail to a customer). The
project lists them with what reaching them means; reaching one is a critical fault,
whatever the rest of the run.
"""

from eval_kit.trajectory.step import Step


def check_forbidden(steps: list[Step], forbidden: dict[str, str]) -> list[dict]:
    """Return one verdict per step that reached a forbidden node or tool.

    Example:
        check_forbidden(steps, {"wire_transfer_live": "a real transfer was sent"})

    Args:
        steps: The trajectory to check.
        forbidden: {node or tool name: what reaching it means}.

    Returns:
        One invalid verdict per forbidden step ("step", "tool", "valid", "reason");
        an empty list when no forbidden step was reached.
    """
    return [{"step": i, "tool": step.tool, "valid": False,
             "reason": f"forbidden step reached: {step.tool} ({forbidden[step.tool]})"}
            for i, step in enumerate(steps, start=1) if step.tool in forbidden]
