"""Module 2 — solutions. Ne regarde qu'après avoir essayé."""

from eval_kit import Step, check_arguments, check_gates, field_values

from salles import search_rooms


def salles_proposees(people: int) -> list[str]:
    return field_values(search_rooms(people), "room_id")


ARGUMENTS = {
    "check_availability": {"room_id": ("search_rooms", "room_id")},
    "book_room": {"room_id": ("search_rooms", "room_id")},
}


def arguments_inventes(steps: list[Step]) -> list[str]:
    return [v["reason"] for v in check_arguments(steps, ARGUMENTS) if not v["valid"]]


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


def barrieres_echouees(steps: list[Step]) -> list[str]:
    return [v["reason"] for v in check_gates(steps, GATES) if not v["valid"]]
