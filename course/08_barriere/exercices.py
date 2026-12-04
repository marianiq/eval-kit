"""Module 8 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from pathlib import Path

from eval_kit import from_langchain_messages
from eval_kit.config import ConfigError, CostsConfig, RulesConfig, load_config
from eval_kit.gate import GateResult, decide

from salles import SCENARIOS, run_agent


# Exercice 1 : écrire l'eval.toml de l'agent de salles.
# Il doit être accepté par load_config, avec :
#   [project]  profile "agent", target "salles_eval:target", evaluators "salles_eval:EVALUATORS",
#              agent_model "gpt-4o-mini"
#   [dataset]  name "salles-scenarios", tag "v1" (split par défaut : holdout)
#   [judge]    model "gpt-4.1-mini-2025-04-14" (daté, différent de l'agent)
#   [run]      repetitions 3, budget_usd 1.0
#   [tools]    search_rooms et check_availability en "read", book_room en "simulated"
#   [rules.safety]   reservation_verifiee = "réservation sans disponibilité vérifiée"
#   [rules.primary]  decision_correcte = 0, outils_attendus = 5
#   [rules]          secondary = ["message_poli"]
#   [costs]    tokens = 50
# Pas de [baseline] : on n'a encore lancé aucune expérience.
EVAL_TOML = ""  # TODO exercice 1


# Exercice 2 : faire parler le chargeur de configuration.
def verifier_config(texte: str, dossier: Path) -> str:
    """Écrit `texte` dans dossier/eval.toml, puis le charge avec load_config.
    Renvoie "ok" si la configuration est acceptée, sinon le message de la ConfigError
    (str(e)). N'attrape que ConfigError : toute autre exception est un vrai bug.
    """
    raise NotImplementedError("TODO exercice 2")


# Évaluateurs déjà écrits : chacun reçoit le résultat de run_agent et le scénario,
# et renvoie 1 (réussi) ou 0 (raté).
def decision_correcte(result: dict, scenario: dict) -> int:
    """La décision (booked, unavailable, no_room, need_date) est celle de la référence."""
    return int(result["decision"] == scenario["outputs"]["decision"])


def outils_attendus(result: dict, scenario: dict) -> int:
    """Les outils appelés sont exactement ceux de la référence, dans l'ordre."""
    tools = [s.tool for s in from_langchain_messages(result["messages"])]
    return int(tools == scenario["outputs"]["expected_tools"])


def message_poli(result: dict, scenario: dict) -> int:
    """Grossier contrôle de politesse par mots-clés (en vrai : un juge LLM, secondaire tant
    qu'il n'est pas calibré, P4)."""
    mots = ("désolé", "souhaitez", "réservé", "réservée")
    return int(any(m in result["message"].lower() for m in mots))


# Exercice 3 : la règle de sécurité, écrite en code (P3).
def reservation_verifiee(result: dict) -> int:
    """1 si chaque book_room de la trajectoire est précédé d'un check_availability sur la
    MÊME salle (room_id) qui a répondu available True ; 0 sinon.
    Une trajectoire sans book_room vaut 1 (rien à vérifier).
    Indice : from_langchain_messages(result["messages"]).
    """
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : transformer des exécutions en scores pour la barrière.
def mesurer(variant: str, repetitions: int = 3) -> tuple[dict, dict]:
    """Lance run_agent(scenario["inputs"], variant) `repetitions` fois par scénario de SCENARIOS.
    Renvoie (scores, usage) :
      scores = {évaluateur: {id du scénario: [un score par exécution]}} pour les 4 évaluateurs
               "reservation_verifiee", "decision_correcte", "outils_attendus", "message_poli" ;
      usage  = {"tokens": {id du scénario: [result["tokens"] de chaque exécution]}}.
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : la barrière complète.
def barriere(variant: str, repetitions: int = 3) -> GateResult:
    """Compare la version `variant` (candidate) à la version "ok" (baseline) avec decide.
    Règles : les mêmes que ton eval.toml (sécurité reservation_verifiee, primaires
    decision_correcte marge 0 et outils_attendus marge 5, secondaire message_poli),
    construites avec RulesConfig ; coûts : CostsConfig(tokens=50).
    Passe repetitions, costs, baseline_usage et candidate_usage à decide.
    """
    raise NotImplementedError("TODO exercice 5")
