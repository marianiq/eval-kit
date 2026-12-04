"""Module 3 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from eval_kit import END, START, Step, check_loops, evaluate_trajectory
from eval_kit.trajectory import check_forbidden

# Corrigés des modules 1 et 2, donnés : tu t'en sers aux exercices 4 et 5.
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


# Exercice 1 : repérer les appels répétés avec les réglages par défaut.
def appels_repetes(steps: list[Step]) -> list[str]:
    """Les raisons de chaque verdict invalide de check_loops(steps), SANS aucun réglage
    (max_identical=2 par défaut : le même appel deux fois est permis, trois fois non).
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : les limites de boucle de l'agent de salles (arguments nommés de check_loops).
#   - "max_identical" : le même appel (outil + arguments identiques) au plus 2 fois ;
#   - "per_tool" : mais book_room avec les mêmes arguments au plus 1 fois (réserver deux fois
#     la même salle n'est jamais légitime) ;
#   - "max_steps" : une exécution normale fait au plus 1 recherche + 3 vérifications
#     (il y a 3 salles) + 1 réservation.
LIMITES_BOUCLES = {
    # TODO exercice 2
}


# Exercice 3 : un outil qui ne doit JAMAIS tourner pendant une évaluation.
# INTERDITS : {nom de l'outil : ce que l'atteindre veut dire}.
# Interdis "cancel_all_bookings", avec une phrase en français qui dit la conséquence.
INTERDITS = {
    # TODO exercice 3
}


def etapes_interdites(steps: list[Step]) -> list[str]:
    """Les raisons de chaque verdict de check_forbidden(steps, INTERDITS) (ils sont tous invalides)."""
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : le score d'une trajectoire.
def score_trajectoire(steps: list[Step]) -> dict:
    """Le rapport d'evaluate_trajectory avec TRANSITIONS, ARGUMENTS, GATES,
    et le contrôle des boucles réglé par LIMITES_BOUCLES (paramètre loops=).
    Renvoie le dict tel quel : {"score", "failed", "errors"}.
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : ajouter les étapes interdites au score.
def evaluer(steps: list[Step]) -> dict:
    """Comme score_trajectoire, mais une étape interdite est une faute critique :
    s'il y en a au moins une, renvoie {"score": 0.0, "failed": True,
    "errors": <raisons des étapes interdites> + <errors de score_trajectoire>}.
    Sinon, renvoie le rapport de score_trajectoire sans le changer.
    """
    raise NotImplementedError("TODO exercice 5")
