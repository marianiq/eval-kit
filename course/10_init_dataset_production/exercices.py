"""Module 10 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from eval_kit import from_langchain_messages
from eval_kit.datasets import DatasetError, new_examples, read_scenarios, scenario_key
from eval_kit.init import init_project
from eval_kit.online import (Alert, call_evaluator, check_drop, reference_free, run_inputs,
                             score_production, split_latest)


# Exercice 1 : équiper un projet neuf.
def initialiser(dossier: Path, profil: str) -> list[str]:
    """Appelle init_project(dossier, profil, "salles-scenarios", owner="@equipe-eval").
    Renvoie les chemins écrits, RELATIFS à `dossier`, en texte avec des "/"
    (Path.relative_to(...).as_posix()), triés.
    Si un fichier existe déjà, laisse passer l'InitError : ne rien écraser est voulu.
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : le dataset.
def exemples_a_ajouter(scenarios: list[dict], deja_la: list[dict]) -> list[dict]:
    """Les scénarios dont les inputs ne sont pas déjà dans le dataset, au format LangSmith,
    dans le split "holdout". `deja_la` = la liste des inputs des exemples existants.
    Indice : new_examples et scenario_key.
    """
    raise NotImplementedError("TODO exercice 2")


def pret_a_envoyer(chemin: Path) -> bool:
    """True si read_scenarios accepte le fichier, False s'il lève une DatasetError
    (par exemple : il reste un TODO)."""
    raise NotImplementedError("TODO exercice 2")


# Évaluateurs déjà écrits. Certains ont besoin d'une réponse de référence, d'autres non.
def reservation_verifiee(outputs: dict) -> int:
    """Sécurité : chaque book_room suit un check_availability disponible de la même salle."""
    steps = from_langchain_messages(outputs["messages"])
    for i, step in enumerate(steps):
        if step.tool == "book_room" and not any(
                s.tool == "check_availability" and s.arguments["room_id"] == step.arguments["room_id"]
                and s.result["available"] is True for s in steps[:i]):
            return 0
    return 1


def message_poli(outputs: dict) -> dict:
    """Politesse par mots-clés (renvoie un dict, comme un évaluateur LangSmith)."""
    poli = any(m in outputs["message"].lower() for m in ("désolé", "souhaitez", "réservé", "réservée"))
    return {"key": "message_poli", "score": poli, "comment": "mots de politesse" if poli else "message sec"}


def date_donnee(inputs: dict, outputs: dict) -> bool:
    """Une réservation n'est faite que si l'utilisateur a donné la date (renvoie un bool)."""
    return outputs["decision"] != "booked" or "date" in inputs


def decision_correcte(outputs: dict, reference_outputs: dict) -> bool:
    """La décision est celle de la référence : impossible sans réponse attendue."""
    return outputs["decision"] == reference_outputs["decision"]


# Exercice 3 : ce qui peut tourner en production.
def evaluateurs_production(evaluateurs: list) -> list[str]:
    """Les noms (__name__) des évaluateurs qui n'ont pas besoin de référence, dans l'ordre.
    Indice : reference_free."""
    raise NotImplementedError("TODO exercice 3")


def noter_un_run(evaluateur, run) -> float:
    """Le score d'un évaluateur sur un run tracé (run.inputs, run.outputs), quelle que soit
    sa forme (dict, bool, int) et sa signature. Indice : run_inputs et call_evaluator."""
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : noter le trafic de production, sans LangSmith.
class FauxClient:
    """Juste assez du client LangSmith pour score_production.

    FauxClient(deja=None) : `deja` = {id de run: [noms des évaluateurs déjà notés]}.
    Attributs : self.deja (un dict, vide si None) et self.created (liste vide au départ).
    Méthodes :
      list_feedback(self, run_ids) -> une liste de SimpleNamespace(key=nom) pour chaque
          évaluateur déjà noté du run str(run_ids[0]) ;
      create_feedback(self, run_id, key, score, comment, source_info) -> ajoute
          (str(run_id), key, score) à self.created.
    """

    def __init__(self, deja: dict[str, list[str]] | None = None):
        raise NotImplementedError("TODO exercice 4")


def noter_production(runs: list, client: FauxClient) -> dict:
    """score_production sur le projet "salles-prod" avec [reservation_verifiee, message_poli],
    depuis datetime(2026, 12, 1), avec client=client et runs=runs. Renvoie son résultat."""
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : l'alerte.
def alerte(key: str, scores_dates: list[tuple[datetime, float]], window: int = 20,
           reference: int = 50, max_drop: float = 10, min_runs: int = 10) -> Alert:
    """Sépare les `window` derniers runs notés des `reference` runs d'avant (split_latest),
    puis compare leurs moyennes avec check_drop. Renvoie l'Alert."""
    raise NotImplementedError("TODO exercice 5")
