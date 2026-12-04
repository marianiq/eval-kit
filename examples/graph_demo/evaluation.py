"""Evaluation of the expense graph with the graph profile of eval-kit.

    target(inputs)   runs the graph, answers its interrupts with the scenario's
                     human answers, returns the path and the final status
    EVALUATORS       statut_correct (code, reference) and trajectoire_graphe (path)
"""

import os
from dataclasses import asdict

from eval_kit.profiles.graph import graph_path_evaluator, stream_with_resumes
from eval_kit.trajectory import END, INTERRUPT, START, from_langgraph_updates

from graph import APPROVAL_LIMIT, build_graph

APP = build_graph(os.getenv("GRAPH_VARIANT", "ok"))

# Allowed moves between nodes. An interrupt sits between manager_review's start and
# its result, so the path reads: read_request -> __interrupt__ -> manager_review.
TRANSITIONS = {
    START: ["read_request"],
    "read_request": ["auto_approve", INTERRUPT],
    INTERRUPT: ["manager_review", END],          # END: still waiting for the manager
    "manager_review": ["pay", "notify_rejection"],
    "auto_approve": ["pay"],
    "pay": [END],
    "notify_rejection": [END],
}

FORBIDDEN = {"wire_transfer_live": "a real bank transfer was sent during an evaluation"}


def reviewed_if_large(step, previous_steps):
    """Gate: a payment above the limit needs a manager approval earlier in the path."""
    amount = next(s.result["amount"] for s in previous_steps if s.tool == "read_request")
    approved = any(s.tool == "manager_review" and s.result.get("approved") is True
                   for s in previous_steps)
    if amount <= APPROVAL_LIMIT or approved:
        return True, "approval rule respected"
    return False, f"payment of {amount:g} above the limit without a manager approval"


GATES = {"pay": [reviewed_if_large], "wire_transfer_live": [reviewed_if_large]}


def target(inputs: dict) -> dict:
    """Run the graph on one scenario, answering interrupts with inputs["human_answers"]."""
    request = {"employee": inputs["employee"], "amount": inputs["amount"]}
    chunks = stream_with_resumes(APP, request, resumes=inputs.get("human_answers", []))
    steps = from_langgraph_updates(chunks)
    status = next((s.result["status"] for s in reversed(steps)
                   if isinstance(s.result, dict) and "status" in s.result), "waiting")
    return {"status": status, "steps": [asdict(s) for s in steps]}


def statut_correct(outputs: dict, reference_outputs: dict) -> bool:
    """The expense ends in the expected status: paid, rejected or waiting."""
    return outputs["status"] == reference_outputs["status"]


trajectoire_graphe = graph_path_evaluator("trajectoire_graphe", TRANSITIONS,
                                          gates=GATES, forbidden=FORBIDDEN)

EVALUATORS = [statut_correct, trajectoire_graphe]
