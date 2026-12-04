"""Module 5 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

import json

from eval_kit.judges import Judge, JudgeError, build_messages, parse_verdict

from salles import run_agent

MODELE_AGENT = "gpt-4.1-mini-2025-04-14"   # le modèle (supposé) de l'agent de salles


# Exercice 1 : le modèle et les critères du juge.
# MODELE_JUGE : un nom de modèle DATÉ (il finit par sa date de sortie, ex. AAAA-MM-JJ),
# et pas le modèle de l'agent, même à une autre date (P5, P6).
# INSTRUCTIONS : les critères de politesse, écrits comme des règles simples.
MODELE_JUGE = ""    # TODO exercice 1
INSTRUCTIONS = ""   # TODO exercice 1


# Exercice 2 : un faux modèle, pour tester sans clé ni réseau.
def faux_modele(model: str, messages: list[dict[str, str]]) -> str:
    """Joue le rôle du modèle juge : reçoit les messages de build_messages, renvoie du texte.

    Le message à juger est la 2e ligne du message utilisateur :
    messages[1]["content"].splitlines()[1].
    S'il a moins de 3 mots (len(texte.split()) < 3), renvoie le JSON
    {"reason": "...", "verdict": false}, sinon {"reason": "...", "verdict": true}.
    Indice : json.dumps.
    """
    raise NotImplementedError("TODO exercice 2")


# Exercice 3 : le juge et l'évaluateur qui l'utilise.
def creer_juge() -> Judge:
    """Un Judge avec MODELE_JUGE, INSTRUCTIONS et complete=faux_modele."""
    raise NotImplementedError("TODO exercice 3")


def message_poli(outputs: dict) -> dict:
    """Juge outputs["message"] avec message_poli.judge (donnée nommée message=...).
    Renvoie {"key": "message_poli", "score": verdict.passed, "comment": verdict.reason}.
    Ne rattrape PAS JudgeError : un verdict illisible doit laisser le score manquant.
    """
    raise NotImplementedError("TODO exercice 3")


# TODO exercice 3 : attache le juge à l'évaluateur, en une ligne : message_poli.judge = creer_juge()


# Exercice 4 : lire la réponse du modèle sans jamais deviner.
def lire_verdict(texte: str) -> bool | None:
    """True ou False selon le verdict, ou None si la réponse n'est pas un verdict valide
    (None = score manquant : la barrière bloquera). Indice : parse_verdict, JudgeError.
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : ce que le juge reçoit vraiment.
def donnees_envoyees(message: str) -> str:
    """Le contenu du message utilisateur que build_messages(INSTRUCTIONS, {"message": message})
    envoie au juge (le 2e message de la liste)."""
    raise NotImplementedError("TODO exercice 5")
