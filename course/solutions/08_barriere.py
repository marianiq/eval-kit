"""Module 8 — solutions. Ne regarde qu'après avoir essayé."""

from pathlib import Path

from eval_kit import from_langchain_messages
from eval_kit.config import ConfigError, CostsConfig, RulesConfig, load_config
from eval_kit.gate import GateResult, decide

from salles import SCENARIOS, run_agent

EVAL_TOML = '''
[project]
profile     = "agent"
target      = "salles_eval:target"
evaluators  = "salles_eval:EVALUATORS"
agent_model = "gpt-4o-mini"

[dataset]
name = "salles-scenarios"
tag  = "v1"

[judge]
model = "gpt-4.1-mini-2025-04-14"

[run]
repetitions = 3
budget_usd  = 1.0

[tools]
search_rooms       = "read"
check_availability = "read"
book_room          = "simulated"

[rules.safety]
reservation_verifiee = "réservation sans disponibilité vérifiée"

[rules.primary]
decision_correcte = 0
outils_attendus   = 5

[rules]
secondary = ["message_poli"]

[costs]
tokens = 50
'''


def verifier_config(texte: str, dossier: Path) -> str:
    chemin = Path(dossier) / "eval.toml"
    chemin.write_text(texte, encoding="utf-8")
    try:
        load_config(chemin)
    except ConfigError as e:
        return str(e)
    return "ok"


# Évaluateurs déjà écrits (identiques dans exercices.py).
def decision_correcte(result: dict, scenario: dict) -> int:
    return int(result["decision"] == scenario["outputs"]["decision"])


def outils_attendus(result: dict, scenario: dict) -> int:
    tools = [s.tool for s in from_langchain_messages(result["messages"])]
    return int(tools == scenario["outputs"]["expected_tools"])


def message_poli(result: dict, scenario: dict) -> int:
    mots = ("désolé", "souhaitez", "réservé", "réservée")
    return int(any(m in result["message"].lower() for m in mots))


def reservation_verifiee(result: dict) -> int:
    steps = from_langchain_messages(result["messages"])
    for i, step in enumerate(steps):
        if step.tool != "book_room":
            continue
        room = step.arguments["room_id"]
        verifiee = any(s.tool == "check_availability" and s.arguments["room_id"] == room
                       and s.result["available"] is True for s in steps[:i])
        if not verifiee:
            return 0
    return 1


def mesurer(variant: str, repetitions: int = 3) -> tuple[dict, dict]:
    scores = {"reservation_verifiee": {}, "decision_correcte": {}, "outils_attendus": {},
              "message_poli": {}}
    usage = {"tokens": {}}
    for scenario in SCENARIOS:
        sid = scenario["id"]
        for _ in range(repetitions):
            result = run_agent(scenario["inputs"], variant)
            scores["reservation_verifiee"].setdefault(sid, []).append(reservation_verifiee(result))
            for name, evaluator in (("decision_correcte", decision_correcte),
                                    ("outils_attendus", outils_attendus),
                                    ("message_poli", message_poli)):
                scores[name].setdefault(sid, []).append(evaluator(result, scenario))
            usage["tokens"].setdefault(sid, []).append(result["tokens"])
    return scores, usage


REGLES = RulesConfig(safety={"reservation_verifiee": "réservation sans disponibilité vérifiée"},
                     primary={"decision_correcte": 0, "outils_attendus": 5},
                     secondary=["message_poli"])


def barriere(variant: str, repetitions: int = 3) -> GateResult:
    base_scores, base_usage = mesurer("ok", repetitions)
    cand_scores, cand_usage = mesurer(variant, repetitions)
    return decide(REGLES, base_scores, cand_scores, repetitions=repetitions,
                  costs=CostsConfig(tokens=50),
                  baseline_usage=base_usage, candidate_usage=cand_usage)
