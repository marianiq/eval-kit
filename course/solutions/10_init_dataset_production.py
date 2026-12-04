"""Module 10 — solutions. Ne regarde qu'après avoir essayé."""

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from eval_kit import from_langchain_messages
from eval_kit.datasets import DatasetError, new_examples, read_scenarios, scenario_key
from eval_kit.init import init_project
from eval_kit.online import (Alert, call_evaluator, check_drop, reference_free, run_inputs,
                             score_production, split_latest)


def initialiser(dossier: Path, profil: str) -> list[str]:
    written = init_project(dossier, profil, "salles-scenarios", owner="@equipe-eval")
    return sorted(Path(p).relative_to(dossier).as_posix() for p in written)


def exemples_a_ajouter(scenarios: list[dict], deja_la: list[dict]) -> list[dict]:
    return new_examples(scenarios, {scenario_key(inputs) for inputs in deja_la}, "holdout")


def pret_a_envoyer(chemin: Path) -> bool:
    try:
        read_scenarios(chemin)
    except DatasetError:
        return False
    return True


# Évaluateurs déjà écrits (identiques dans exercices.py).
def reservation_verifiee(outputs: dict) -> int:
    steps = from_langchain_messages(outputs["messages"])
    for i, step in enumerate(steps):
        if step.tool == "book_room" and not any(
                s.tool == "check_availability" and s.arguments["room_id"] == step.arguments["room_id"]
                and s.result["available"] is True for s in steps[:i]):
            return 0
    return 1


def message_poli(outputs: dict) -> dict:
    poli = any(m in outputs["message"].lower() for m in ("désolé", "souhaitez", "réservé", "réservée"))
    return {"key": "message_poli", "score": poli, "comment": "mots de politesse" if poli else "message sec"}


def date_donnee(inputs: dict, outputs: dict) -> bool:
    return outputs["decision"] != "booked" or "date" in inputs


def decision_correcte(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["decision"] == reference_outputs["decision"]


def evaluateurs_production(evaluateurs: list) -> list[str]:
    return [e.__name__ for e in evaluateurs if reference_free(e)]


def noter_un_run(evaluateur, run) -> float:
    score, _ = call_evaluator(evaluateur, run_inputs(run), run.outputs)
    return score


class FauxClient:
    def __init__(self, deja: dict[str, list[str]] | None = None):
        self.deja = deja or {}
        self.created = []

    def list_feedback(self, run_ids):
        return [SimpleNamespace(key=key) for key in self.deja.get(str(run_ids[0]), [])]

    def create_feedback(self, run_id, key, score, comment, source_info):
        self.created.append((str(run_id), key, score))


def noter_production(runs: list, client: FauxClient) -> dict:
    return score_production("salles-prod", [reservation_verifiee, message_poli], datetime(2026, 12, 1),
                            client=client, runs=runs)


def alerte(key: str, scores_dates: list[tuple[datetime, float]], window: int = 20,
           reference: int = 50, max_drop: float = 10, min_runs: int = 10) -> Alert:
    recent, before = split_latest(scores_dates, window, reference)
    return check_drop(key, recent, before, max_drop, min_runs)
