"""Module 5 — solutions. Ne regarde qu'après avoir essayé."""

import json

from eval_kit.judges import Judge, JudgeError, build_messages, parse_verdict

from salles import run_agent

MODELE_AGENT = "gpt-4.1-mini-2025-04-14"   # le modèle (supposé) de l'agent de salles


MODELE_JUGE = "gpt-4o-2024-08-06"
INSTRUCTIONS = """Tu évalues le message qu'un assistant de réservation de salles envoie à un client.
Critères :
- le message est poli : pas de ton sec, pas d'ordre, pas de reproche au client ;
- le message est une phrase complète et claire, pas un mot isolé."""


def faux_modele(model: str, messages: list[dict[str, str]]) -> str:
    message = messages[1]["content"].splitlines()[1]
    if len(message.split()) < 3:
        return json.dumps({"reason": "Message trop court, ton sec.", "verdict": False})
    return json.dumps({"reason": "Phrase complète.", "verdict": True})


def creer_juge() -> Judge:
    return Judge(MODELE_JUGE, INSTRUCTIONS, complete=faux_modele)


def message_poli(outputs: dict) -> dict:
    verdict = message_poli.judge(message=outputs["message"])
    return {"key": "message_poli", "score": verdict.passed, "comment": verdict.reason}


message_poli.judge = creer_juge()


def lire_verdict(texte: str) -> bool | None:
    try:
        return parse_verdict(texte).passed
    except JudgeError:
        return None


def donnees_envoyees(message: str) -> str:
    return build_messages(INSTRUCTIONS, {"message": message})[1]["content"]
