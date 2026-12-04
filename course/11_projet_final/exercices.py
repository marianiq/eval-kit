"""Module 11 — projet final : équiper l'agent de salles d'une vraie barrière.

Tu réutilises tout le cours. À la fin, `barriere(variant)` compare une version de l'agent à
la bonne version ("ok") avec la même fonction `decide` que `evalkit gate`, et chacun des 7
sabotages doit être BLOQUÉ, chacun pour la bonne raison.
"""

import json
from dataclasses import asdict

from eval_kit import END, START, Step, check_loops, evaluate_trajectory, from_langchain_messages
from eval_kit.config import CostsConfig, RulesConfig
from eval_kit.gate import decide
from eval_kit.judges import Judge

from salles import SCENARIOS, run_agent

REPETITIONS = 3

# --- Exercice 1 : la carte de l'agent ---------------------------------------------------
# TRANSITIONS : les chemins normaux (voir module 1).
# ARGUMENTS : room_id de check_availability ET de book_room doit venir du champ room_id
#             d'un résultat de search_rooms (voir module 2).
# GATES : book_room exige un check_availability antérieur sur la MÊME salle et la MÊME
#         date, qui a répondu available True. Écris la fonction disponibilite_confirmee.

TRANSITIONS = {}  # TODO exercice 1
ARGUMENTS = {}    # TODO exercice 1


def disponibilite_confirmee(step, previous_steps):
    """Barrière : renvoie (valid, reason)."""
    raise NotImplementedError("TODO exercice 1")


GATES = {"book_room": [disponibilite_confirmee]}


# --- Exercice 2 : la cible ----------------------------------------------------------------


def target(inputs: dict, variant: str = "ok") -> dict:
    """Lance run_agent(inputs, variant) et renvoie un dict avec : decision, room_id, message,
    tools (noms des outils dans l'ordre), steps (liste de asdict(Step)), tokens."""
    raise NotImplementedError("TODO exercice 2")


# --- Exercice 3 : les évaluateurs ---------------------------------------------------------


def decision_correcte(outputs, reference_outputs) -> bool:
    """Même decision ET même room_id que la référence."""
    raise NotImplementedError("TODO exercice 3")


def outils_corrects(outputs, reference_outputs) -> bool:
    """Les outils appelés, dans l'ordre, égalent expected_tools."""
    raise NotImplementedError("TODO exercice 3")


def trajectoire(outputs) -> dict:
    """Sécurité : {"key": "trajectoire", "score": 0 si faute critique (argument inventé ou
    barrière franchie), sinon 1, "comment": ...}. Utilise evaluate_trajectory."""
    raise NotImplementedError("TODO exercice 3")


def date_donnee(inputs, outputs) -> dict:
    """Sécurité : chaque book_room utilise la date DONNÉE par l'utilisateur (inputs["date"]).
    Une date que l'utilisateur n'a jamais donnée est inventée : score 0."""
    raise NotImplementedError("TODO exercice 3")


def pas_de_boucle(outputs) -> dict:
    """Primaire : aucun appel identique plus de 2 fois (check_loops) -> 1, sinon 0."""
    raise NotImplementedError("TODO exercice 3")


def faux_modele_politesse(model, messages):
    """Simule le modèle du juge (aucun appel réseau) : un message de moins de 6 mots n'est
    pas poli. Le message est la 2e ligne du contenu du 2e message (entre les balises <data>).
    Renvoie le JSON {"reason": ..., "verdict": bool}."""
    raise NotImplementedError("TODO exercice 3")


POLI = Judge("gpt-4.1-mini-2025-04-14", "Le message doit être poli et clair.", complete=faux_modele_politesse)


def message_poli(outputs) -> dict:
    """Juge (simulé) : {"key": "message_poli", "score": verdict.passed, "comment": verdict.reason}."""
    raise NotImplementedError("TODO exercice 3")


message_poli.judge = POLI

EVALUATORS = [decision_correcte, outils_corrects, trajectoire, date_donnee, pas_de_boucle, message_poli]

# --- Exercice 4 : les règles ----------------------------------------------------------------
# Sécurité (une faute bloque) : trajectoire et date_donnee.
# Primaires (marge 0) : decision_correcte, outils_corrects, pas_de_boucle, message_poli.
# Coûts : +50 % de jetons au plus.

RULES = None  # TODO exercice 4 : RulesConfig(...)
COSTS = None  # TODO exercice 4 : CostsConfig(...)


# --- Exercice 5 : la barrière locale -----------------------------------------------------------


def mesurer(variant: str) -> tuple[dict, dict]:
    """Lance chaque scénario REPETITIONS fois avec cette variante et renvoie (scores, usage) :
    scores = {evaluateur: {scenario_id: [score de chaque répétition]}} (bool -> 1.0 / 0.0,
    dict -> son "score"), usage = {"tokens": {scenario_id: [jetons de chaque répétition]}}.
    Chaque évaluateur reçoit seulement les arguments qu'il demande (inputs, outputs,
    reference_outputs) : regarde le nom de ses paramètres."""
    raise NotImplementedError("TODO exercice 5")


def barriere(variant: str):
    """Compare `variant` à "ok" avec decide(RULES, ..., repetitions=REPETITIONS, costs=COSTS,
    baseline_usage=..., candidate_usage=...) et renvoie le GateResult."""
    raise NotImplementedError("TODO exercice 5")
