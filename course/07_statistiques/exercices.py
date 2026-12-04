"""Module 7 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from eval_kit.stats import (bootstrap_diff_ci, bootstrap_mean_ci, consistency, detectable_drop,
                            scenarios_needed)

from salles import SCENARIOS, run_agent

# ---- Donné : les notes d'un juge LLM bruité, 3 répétitions par scénario (1 = conforme). ----
NOTES_JUGE = {
    "s1": [1, 1, 1], "s2": [1, 1, 1], "s3": [1, 0, 1], "s4": [1, 0, 0],
    "s5": [1, 1, 1], "s6": [0, 0, 0], "s7": [1, 1, 1], "s8": [1, 1, 0],
}


# Exercice 1 : les notes de l'agent, scénario par scénario, répétition par répétition.
def scores(variant: str, repetitions: int = 3) -> dict[str, list[float]]:
    """{id du scénario: [note de chaque répétition]} pour les 8 SCENARIOS.
    Une répétition = un appel run_agent(s["inputs"], variant). Note 1.0 si la décision ET la
    salle (result["decision"], result["room_id"]) sont celles de s["outputs"], sinon 0.0.
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : la constance (pass^k).
def stabilite(par_scenario: dict[str, list[float]]) -> tuple[float, list[str]]:
    """(pass^k, liste triée des scénarios instables). Indice : consistency."""
    raise NotImplementedError("TODO exercice 2")


# Exercice 3 : le score moyen et son intervalle, en points.
def score_moyen(par_scenario: dict[str, list[float]]) -> tuple[float, float, float]:
    """(moyenne, borne basse, borne haute) en points (0 à 100).
    D'abord la moyenne des répétitions de CHAQUE scénario, puis bootstrap_mean_ci sur ces
    moyennes (une valeur par scénario, jamais une par exécution).
    """
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : la décision de non-infériorité.
def bloque(baseline: dict, candidat: dict, marge: float) -> bool:
    """True si la baisse est PROUVÉE au-delà de la marge (en points) :
    la borne haute de bootstrap_diff_ci(baseline, candidat) est sous -marge / 100.
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : la puissance du dataset.
def baisse_prouvable(n_scenarios: int) -> float:
    """La plus petite baisse, en points, que la barrière peut prouver avec n scénarios.
    Indice : detectable_drop(n) scénarios cassés sur n.
    """
    raise NotImplementedError("TODO exercice 5")


def scenarios_pour(points: float) -> int:
    """Combien de scénarios il faut pour prouver une baisse de `points` points.
    Indice : scenarios_needed attend une fraction (0.10 = 10 points).
    """
    raise NotImplementedError("TODO exercice 5")
