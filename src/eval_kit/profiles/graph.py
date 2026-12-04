"""Graph profile: evaluate the path a LangGraph graph took, interrupts included.

Typical target:
    def target(inputs):
        chunks = stream_with_resumes(app, {"amount": inputs["amount"]},
                                     resumes=inputs.get("human_answers", []))
        return {"steps": [asdict(s) for s in from_langgraph_updates(chunks)], ...}

Typical evaluator:
    trajectoire_graphe = graph_path_evaluator("trajectoire_graphe", TRANSITIONS,
                                              gates=GATES, forbidden=FORBIDDEN)
"""

import uuid
from collections.abc import Callable

from eval_kit.trajectory import Step, check_forbidden, evaluate_trajectory
from eval_kit.trajectory.adapters import INTERRUPT


def stream_with_resumes(app, first_input, resumes: list, thread_id: str | None = None) -> list[dict]:
    """Run a compiled graph and answer its interrupts with prepared human answers.

    In an evaluation nobody is there to approve: the scenario holds the human's
    answers, given one by one to each interrupt (Command(resume=answer)). When the
    answers run out, the graph stays paused, as it would in production.

    Args:
        app: A compiled LangGraph graph with a checkpointer.
        first_input: The input of the first run.
        resumes: The human answers, in the order the interrupts come.
        thread_id: Conversation id; a new one by default.

    Returns:
        Every streamed chunk (stream_mode="updates"), first run and resumes, in order.
    """
    from langgraph.types import Command  # imported here: only the graph profile needs it

    config = {"configurable": {"thread_id": thread_id or str(uuid.uuid4())}}
    chunks = list(app.stream(first_input, config, stream_mode="updates"))
    answers = list(resumes)
    while answers and any(INTERRUPT in chunk for chunk in chunks[-1:]):
        chunks += list(app.stream(Command(resume=answers.pop(0)), config, stream_mode="updates"))
    return chunks


def graph_path_evaluator(key: str, transitions: dict, gates: dict | None = None,
                         forbidden: dict[str, str] | None = None,
                         loops: dict | None = None) -> Callable[[dict], dict]:
    """Build an evaluator that scores the path of a graph run stored in outputs["steps"].

    Scoring (same rule as evaluate_trajectory): a forbidden node or a failed gate
    is critical (score 0); otherwise forbidden transitions and loops lower the score.

    Args:
        key: Name of the evaluator, as written in eval.toml [rules].
        transitions: Allowed successors of each node, START, END and INTERRUPT included.
        gates: {node: [gate functions]}, see check_gates.
        forbidden: {node: what reaching it means}, see check_forbidden.
        loops: Keyword arguments of check_loops, or None.

    Returns:
        A function outputs -> {"key", "score", "comment"} for client.evaluate.
    """
    def evaluator(outputs: dict) -> dict:
        steps = [Step(**s) for s in outputs["steps"]]
        report = evaluate_trajectory(steps, transitions, {}, gates or {}, loops=loops)
        forbidden_faults = [v["reason"] for v in check_forbidden(steps, forbidden or {})]
        errors = forbidden_faults + report["errors"]
        score = 0.0 if forbidden_faults else report["score"]
        return {"key": key, "score": score, "comment": " ; ".join(errors) or "valid path"}

    evaluator.__name__ = key
    return evaluator
