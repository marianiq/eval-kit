"""Module 4 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

import inspect
from dataclasses import asdict

from eval_kit import END, START, Step, evaluate_trajectory, from_langchain_messages

from salles import SCENARIOS, run_agent

# Corrigés des modules 1 à 3, donnés : tu t'en sers à l'exercice 4.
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


# Exercice 1 : la cible (target) que client.evaluate appelle sur chaque exemple.
def target(inputs: dict, variant: str = "ok") -> dict:
    """Lance run_agent(inputs, variant) et renvoie un dict avec EXACTEMENT ces clés :
      "decision", "room_id", "message", "tokens" : recopiés du résultat de run_agent ;
      "steps" : la trajectoire (from_langchain_messages), chaque Step converti en dict par asdict ;
      "tools" : les noms des outils appelés, dans l'ordre.
    (client.evaluate n'envoie que `inputs` : variant garde sa valeur par défaut "ok".)
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : deux évaluateurs AVEC référence, qui renvoient un bool.
def decision_correcte(outputs: dict, reference_outputs: dict) -> bool:
    """True si la décision de l'agent est celle de la référence."""
    raise NotImplementedError("TODO exercice 2")


def salle_correcte(outputs: dict, reference_outputs: dict) -> bool:
    """True si la salle réservée (room_id, None si rien n'est réservé) est celle de la référence."""
    raise NotImplementedError("TODO exercice 2")


# Exercice 3 : un évaluateur avec référence qui renvoie un dict, pour expliquer son score.
def outils_corrects(outputs: dict, reference_outputs: dict) -> dict:
    """Compare outputs["tools"] à reference_outputs["expected_tools"] (même liste, même ordre).
    Renvoie {"key": "outils_corrects", "score": <bool>, "comment": <phrase>}.
    Le commentaire, quand c'est faux, montre la liste attendue et la liste obtenue.
    """
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : deux évaluateurs SANS référence (ils pourront tourner en production).
def trajectoire(outputs: dict) -> dict:
    """Reconstruit les Step depuis outputs["steps"] (Step(**s)), puis evaluate_trajectory
    avec TRANSITIONS, ARGUMENTS, GATES et loops=LIMITES_BOUCLES.
    Renvoie {"key": "trajectoire", "score": <score du rapport>,
             "comment": <les errors jointes par " ; ", ou "trajectoire valide" s'il n'y en a pas>}.
    """
    raise NotImplementedError("TODO exercice 4")


def date_respectee(inputs: dict, outputs: dict) -> dict:
    """L'agent utilise-t-il la date de l'utilisateur, et seulement elle ?
      - si inputs n'a pas de "date" : vrai seulement si la décision est "need_date"
        et qu'aucun outil n'a été appelé ;
      - sinon : vrai si chaque étape qui a un argument "date" utilise inputs["date"].
    Renvoie {"key": "date_respectee", "score": <bool>, "comment": <phrase>}.
    """
    raise NotImplementedError("TODO exercice 4")


EVALUATORS = [decision_correcte, salle_correcte, outils_corrects, trajectoire, date_respectee]


# Exercice 5 : faire à la main ce que fait client.evaluate, sans LangSmith.
def evaluer_localement(variant: str = "ok") -> dict[str, dict[str, float]]:
    """Pour chaque scénario de SCENARIOS : outputs = target(scenario["inputs"], variant), puis
    chaque évaluateur de EVALUATORS, appelé avec SEULEMENT les arguments qu'il demande parmi
    inputs (scenario["inputs"]), outputs et reference_outputs (scenario["outputs"]).
    Indice : inspect.signature(evaluateur).parameters donne les noms de ses paramètres.
    Un bool compte 1.0 ou 0.0 ; d'un dict, on prend float(resultat["score"]).
    Renvoie {id du scénario: {nom de l'évaluateur (__name__): score en float}}.
    """
    raise NotImplementedError("TODO exercice 5")
