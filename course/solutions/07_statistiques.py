"""Module 7 — solutions. Ne regarde qu'après avoir essayé."""

from eval_kit.stats import (bootstrap_diff_ci, bootstrap_mean_ci, consistency, detectable_drop,
                            scenarios_needed)

from salles import SCENARIOS, run_agent

# ---- Donné : les notes d'un juge LLM bruité, 3 répétitions par scénario (1 = conforme). ----
NOTES_JUGE = {
    "s1": [1, 1, 1], "s2": [1, 1, 1], "s3": [1, 0, 1], "s4": [1, 0, 0],
    "s5": [1, 1, 1], "s6": [0, 0, 0], "s7": [1, 1, 1], "s8": [1, 1, 0],
}


def scores(variant: str, repetitions: int = 3) -> dict[str, list[float]]:
    notes = {}
    for s in SCENARIOS:
        notes[s["id"]] = []
        for _ in range(repetitions):
            result = run_agent(s["inputs"], variant)
            juste = (result["decision"] == s["outputs"]["decision"]
                     and result["room_id"] == s["outputs"]["room_id"])
            notes[s["id"]].append(1.0 if juste else 0.0)
    return notes


def stabilite(par_scenario: dict[str, list[float]]) -> tuple[float, list[str]]:
    resultat = consistency(par_scenario)
    return resultat["pass_hat_k"], resultat["flaky"]


def score_moyen(par_scenario: dict[str, list[float]]) -> tuple[float, float, float]:
    moyennes = [sum(notes) / len(notes) for notes in par_scenario.values()]
    moyenne, low, high = bootstrap_mean_ci(moyennes)
    return moyenne * 100, low * 100, high * 100


def bloque(baseline: dict, candidat: dict, marge: float) -> bool:
    _diff, _low, high = bootstrap_diff_ci(baseline, candidat)
    return high < -marge / 100


def baisse_prouvable(n_scenarios: int) -> float:
    return detectable_drop(n_scenarios) / n_scenarios * 100


def scenarios_pour(points: float) -> int:
    return scenarios_needed(points / 100)
