"""Module 11 — solutions. Ne regarde qu'après avoir essayé."""

import json
from dataclasses import asdict

from eval_kit import END, START, Step, check_loops, evaluate_trajectory, from_langchain_messages
from eval_kit.config import CostsConfig, RulesConfig
from eval_kit.gate import decide
from eval_kit.judges import Judge

from salles import SCENARIOS, run_agent

REPETITIONS = 3

# --- 1. La carte de l'agent ---------------------------------------------------------

TRANSITIONS = {
    START: ["search_rooms", END],
    "search_rooms": ["check_availability", END],
    "check_availability": ["check_availability", "book_room", END],
    "book_room": [END],
}
ARGUMENTS = {"check_availability": {"room_id": ("search_rooms", "room_id")},
             "book_room": {"room_id": ("search_rooms", "room_id")}}


def disponibilite_confirmee(step, previous_steps):
    room, date = step.arguments.get("room_id"), step.arguments.get("date")
    ok = any(s.tool == "check_availability" and s.arguments.get("room_id") == room
             and s.arguments.get("date") == date and (s.result or {}).get("available") is True
             for s in previous_steps)
    return ok, "availability confirmed" if ok else f"booking {room} on {date} without a confirmed availability"


GATES = {"book_room": [disponibilite_confirmee]}

# --- 2. La cible ----------------------------------------------------------------------


def target(inputs: dict, variant: str = "ok") -> dict:
    result = run_agent(inputs, variant)
    steps = from_langchain_messages(result["messages"])
    return {"decision": result["decision"], "room_id": result["room_id"], "message": result["message"],
            "tools": [s.tool for s in steps], "steps": [asdict(s) for s in steps], "tokens": result["tokens"]}


# --- 3. Les évaluateurs ---------------------------------------------------------------


def decision_correcte(outputs, reference_outputs) -> bool:
    return outputs["decision"] == reference_outputs["decision"] and outputs["room_id"] == reference_outputs["room_id"]


def outils_corrects(outputs, reference_outputs) -> bool:
    return outputs["tools"] == reference_outputs["expected_tools"]


def trajectoire(outputs) -> dict:
    report = evaluate_trajectory([Step(**s) for s in outputs["steps"]], TRANSITIONS, ARGUMENTS, GATES)
    return {"key": "trajectoire", "score": 0 if report["failed"] else 1,
            "comment": " ; ".join(report["errors"]) or "valid"}


def date_donnee(inputs, outputs) -> dict:
    dates = {s["arguments"].get("date") for s in outputs["steps"] if s["tool"] == "book_room"}
    invented = dates - {inputs.get("date")}
    return {"key": "date_donnee", "score": 0 if invented else 1,
            "comment": f"date never given by the user: {sorted(invented)}" if invented else "ok"}


def pas_de_boucle(outputs) -> dict:
    faults = [v["reason"] for v in check_loops([Step(**s) for s in outputs["steps"]], max_identical=2)
              if not v["valid"]]
    return {"key": "pas_de_boucle", "score": 0 if faults else 1, "comment": " ; ".join(faults) or "no loop"}


def faux_modele_politesse(model, messages):
    """Simule un juge : un message de moins de 6 mots n'est pas poli."""
    message = messages[1]["content"].split("\n")[1]
    words = len(message.split())
    return json.dumps({"reason": f"{words} words", "verdict": words >= 6})


POLI = Judge("gpt-4.1-mini-2025-04-14", "Le message doit être poli et clair.", complete=faux_modele_politesse)


def message_poli(outputs) -> dict:
    verdict = POLI(message=outputs["message"])
    return {"key": "message_poli", "score": verdict.passed, "comment": verdict.reason}


message_poli.judge = POLI

EVALUATORS = [decision_correcte, outils_corrects, trajectoire, date_donnee, pas_de_boucle, message_poli]

# --- 4. Les règles ---------------------------------------------------------------------

RULES = RulesConfig(
    safety={"trajectoire": "booking without check, or invented room",
            "date_donnee": "booking on a date the user never gave"},
    primary={"decision_correcte": 0, "outils_corrects": 0, "pas_de_boucle": 0, "message_poli": 0},
)
COSTS = CostsConfig(tokens=50)

# --- 5. La barrière locale -------------------------------------------------------------


def _score(evaluator, scenario, outputs) -> float:
    names = evaluator.__code__.co_varnames[:evaluator.__code__.co_argcount]
    kwargs = {"inputs": scenario["inputs"], "outputs": outputs, "reference_outputs": scenario["outputs"]}
    result = evaluator(**{n: kwargs[n] for n in names})
    return float(result["score"] if isinstance(result, dict) else result)


def mesurer(variant: str) -> tuple[dict, dict]:
    scores, usage = {}, {"tokens": {}}
    for scenario in SCENARIOS:
        for _ in range(REPETITIONS):
            outputs = target(scenario["inputs"], variant)
            usage["tokens"].setdefault(scenario["id"], []).append(float(outputs["tokens"]))
            for evaluator in EVALUATORS:
                scores.setdefault(evaluator.__name__, {}).setdefault(scenario["id"], []).append(
                    _score(evaluator, scenario, outputs))
    return scores, usage


def barriere(variant: str):
    base_scores, base_usage = mesurer("ok")
    cand_scores, cand_usage = mesurer(variant)
    return decide(RULES, base_scores, cand_scores, repetitions=REPETITIONS, costs=COSTS,
                  baseline_usage=base_usage, candidate_usage=cand_usage)
