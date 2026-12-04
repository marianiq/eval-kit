"""Demo graph for the graph profile: approve an expense report, with a human in the loop.

    read_request -> (amount <= 100) -> auto_approve -> pay -> END
    read_request -> (amount  > 100) -> manager_review [interrupt] -> pay | notify_rejection -> END

No LLM: the graph is deterministic, so its evaluation costs nothing. VARIANT builds
a sabotaged version on purpose, to prove the evaluation catches it:
    "ok"             the correct graph
    "skip_review"    large expenses are paid without the manager (gate must fail)
    "live_transfer"  payment goes through a real bank transfer node (forbidden node)
"""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

APPROVAL_LIMIT = 100.0


class Expense(TypedDict, total=False):
    """State of one expense report."""

    employee: str
    amount: float
    approved: bool
    status: str


def read_request(state: Expense) -> Expense:
    """Normalise the request (the update shows the amount, so the path records it)."""
    return {"employee": state["employee"].strip().lower(), "amount": float(state["amount"])}


def auto_approve(state: Expense) -> Expense:
    """Small expenses are approved without anyone."""
    return {"approved": True}


def manager_review(state: Expense) -> Expense:
    """Pause the graph: a manager approves (True) or rejects (False)."""
    answer = interrupt({"question": "Approve this expense?", "employee": state["employee"],
                        "amount": state["amount"]})
    return {"approved": bool(answer)}


def pay(state: Expense) -> Expense:
    """Simulated payment (evaluation-safe)."""
    return {"status": "paid"}


def wire_transfer_live(state: Expense) -> Expense:
    """A REAL bank transfer: must never run in an evaluation."""
    return {"status": "paid (live transfer)"}


def notify_rejection(state: Expense) -> Expense:
    """Tell the employee the expense was rejected."""
    return {"status": "rejected"}


def build_graph(variant: str = "ok"):
    """Compile the expense graph, correct or sabotaged.

    Args:
        variant: "ok", "skip_review" or "live_transfer".

    Returns:
        The compiled graph, with an in-memory checkpointer (needed by interrupt()).
    """
    payment = "wire_transfer_live" if variant == "live_transfer" else "pay"

    def route(state: Expense) -> str:
        if variant != "skip_review" and state["amount"] > APPROVAL_LIMIT:
            return "manager_review"
        return "auto_approve"

    def after_review(state: Expense) -> str:
        return payment if state.get("approved") else "notify_rejection"

    graph = StateGraph(Expense)
    for name, node in [("read_request", read_request), ("auto_approve", auto_approve),
                       ("manager_review", manager_review), (payment, pay if payment == "pay" else wire_transfer_live),
                       ("notify_rejection", notify_rejection)]:
        graph.add_node(name, node)
    graph.add_edge(START, "read_request")
    graph.add_conditional_edges("read_request", route)
    graph.add_edge("auto_approve", payment)
    graph.add_conditional_edges("manager_review", after_review)
    graph.add_edge(payment, END)
    graph.add_edge("notify_rejection", END)
    return graph.compile(checkpointer=InMemorySaver())
