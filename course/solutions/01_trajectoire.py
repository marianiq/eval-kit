"""Module 1 — solutions. Ne regarde qu'après avoir essayé."""

from eval_kit import END, START, Step, check_transitions, from_langchain_messages

from salles import run_agent


def trajectoire_reservation() -> list[Step]:
    return [
        Step("search_rooms", {"people": 4}, {"rooms": []}),
        Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, {"available": True}),
        Step("book_room", {"room_id": "R1", "date": "2026-12-10", "people": 4}, {"booking_id": "B-001"}),
    ]


def outils_appeles(request: dict, variant: str = "ok") -> list[str]:
    result = run_agent(request, variant)
    return [step.tool for step in from_langchain_messages(result["messages"])]


TRANSITIONS = {
    START: ["search_rooms", END],
    "search_rooms": ["check_availability", END],
    "check_availability": ["check_availability", "book_room", END],
    "book_room": [END],
}


def transitions_fautives(steps: list[Step]) -> list[str]:
    return [v["reason"] for v in check_transitions(steps, TRANSITIONS) if not v["valid"]]
