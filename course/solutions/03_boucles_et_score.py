"""Module 3 — solutions. Ne regarde qu'après avoir essayé."""

from eval_kit import END, START, Step, check_loops, evaluate_trajectory
from eval_kit.trajectory import check_forbidden

# Corrigés des modules 1 et 2, donnés.
TRANSITIONS = {
    START: ["search_rooms", END],
    "search_rooms": ["check_availability", END],
    "check_availability": ["check_availability", "book_room", END],
    "book_room": [END],
}

ARGUMENTS = {
    "check_availability": {"room_id": ("search_rooms", "room_id")},
    "book_room": {"room_id": ("search_rooms", "room_id")},
}


def disponibilite_verifiee(step: Step, previous_steps: list[Step]) -> tuple[bool, str]:
    room_id, date = step.arguments.get("room_id"), step.arguments.get("date")
    for previous in previous_steps:
        if (previous.tool == "check_availability"
                and previous.arguments.get("room_id") == room_id
                and previous.arguments.get("date") == date
                and isinstance(previous.result, dict)
                and previous.result.get("available") is True):
            return True, f"{room_id} vérifiée libre le {date}"
    return False, f"réservation de {room_id} le {date} : aucune vérification ne la dit libre"


GATES = {"book_room": [disponibilite_verifiee]}


def appels_repetes(steps: list[Step]) -> list[str]:
    return [v["reason"] for v in check_loops(steps) if not v["valid"]]


LIMITES_BOUCLES = {"max_identical": 2, "per_tool": {"book_room": 1}, "max_steps": 5}


INTERDITS = {"cancel_all_bookings": "toutes les réservations des clients ont été annulées"}


def etapes_interdites(steps: list[Step]) -> list[str]:
    return [v["reason"] for v in check_forbidden(steps, INTERDITS)]


def score_trajectoire(steps: list[Step]) -> dict:
    return evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES, loops=LIMITES_BOUCLES)


def evaluer(steps: list[Step]) -> dict:
    report = score_trajectoire(steps)
    interdites = etapes_interdites(steps)
    if interdites:
        return {"score": 0.0, "failed": True, "errors": interdites + report["errors"]}
    return report
