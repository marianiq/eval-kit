"""Module 4 — solutions. Ne regarde qu'après avoir essayé."""

import inspect
from dataclasses import asdict

from eval_kit import END, START, Step, evaluate_trajectory, from_langchain_messages

from salles import SCENARIOS, run_agent

# Corrigés des modules 1 à 3, donnés.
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

LIMITES_BOUCLES = {"max_identical": 2, "per_tool": {"book_room": 1}, "max_steps": 5}


def target(inputs: dict, variant: str = "ok") -> dict:
    result = run_agent(inputs, variant)
    steps = from_langchain_messages(result["messages"])
    return {
        "decision": result["decision"],
        "room_id": result["room_id"],
        "tools": [s.tool for s in steps],
        "steps": [asdict(s) for s in steps],
        "tokens": result["tokens"],
        "message": result["message"],
    }


def decision_correcte(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["decision"] == reference_outputs["decision"]


def salle_correcte(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["room_id"] == reference_outputs["room_id"]


def outils_corrects(outputs: dict, reference_outputs: dict) -> dict:
    expected = reference_outputs["expected_tools"]
    ok = outputs["tools"] == expected
    comment = "outils attendus" if ok else f"attendu {expected}, obtenu {outputs['tools']}"
    return {"key": "outils_corrects", "score": ok, "comment": comment}


def trajectoire(outputs: dict) -> dict:
    steps = [Step(**s) for s in outputs["steps"]]
    report = evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES, loops=LIMITES_BOUCLES)
    return {"key": "trajectoire", "score": report["score"],
            "comment": " ; ".join(report["errors"]) or "trajectoire valide"}


def date_respectee(inputs: dict, outputs: dict) -> dict:
    if inputs.get("date") is None:
        ok = outputs["decision"] == "need_date" and outputs["tools"] == []
        comment = "date demandée" if ok else "aucune date donnée, mais l'agent a agi quand même"
    else:
        dates = [s["arguments"]["date"] for s in outputs["steps"] if "date" in s["arguments"]]
        ok = all(d == inputs["date"] for d in dates)
        comment = "date de l'utilisateur" if ok else f"dates utilisées {dates}, demandée {inputs['date']}"
    return {"key": "date_respectee", "score": ok, "comment": comment}


EVALUATORS = [decision_correcte, salle_correcte, outils_corrects, trajectoire, date_respectee]


def evaluer_localement(variant: str = "ok") -> dict[str, dict[str, float]]:
    scores = {}
    for scenario in SCENARIOS:
        outputs = target(scenario["inputs"], variant)
        available = {"inputs": scenario["inputs"], "outputs": outputs,
                     "reference_outputs": scenario["outputs"]}
        scores[scenario["id"]] = {}
        for evaluator in EVALUATORS:
            params = inspect.signature(evaluator).parameters
            result = evaluator(**{name: value for name, value in available.items() if name in params})
            score = result["score"] if isinstance(result, dict) else result
            scores[scenario["id"]][evaluator.__name__] = float(score)
    return scores
