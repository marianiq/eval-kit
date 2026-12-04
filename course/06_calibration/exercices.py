"""Module 6 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

import json
from pathlib import Path

from eval_kit.calibration import CalibrationResult, calibrate, read_labels
from eval_kit.judges import Judge
from eval_kit.stats import judge_may_block, kappa_ci


# ---- Donné : le juge de politesse du module 5 (faux modèle : moins de 3 mots = KO). ----
def faux_modele(model: str, messages: list[dict[str, str]]) -> str:
    message = messages[1]["content"].splitlines()[1]
    if len(message.split()) < 3:
        return json.dumps({"reason": "Message trop court, ton sec.", "verdict": False})
    return json.dumps({"reason": "Phrase complète.", "verdict": True})


JUGE = Judge("gpt-4o-2024-08-06", "Le message au client est poli et clair.", complete=faux_modele)


def message_poli(outputs: dict) -> dict:
    verdict = JUGE(message=outputs["message"])
    return {"key": "message_poli", "score": verdict.passed, "comment": verdict.reason}


message_poli.judge = JUGE

# ---- Donné : 12 messages étiquetés par un humain (OK = conforme, KO = non conforme). ----
ETIQUETTES_CSV = """id,input,human,message
e01,4 personnes le 2026-12-10,OK,"C'est réservé : salle Atelier (R1) le 2026-12-10, réservation B-001."
e02,2 personnes le 2026-12-10,OK,"C'est réservé : salle Bulle (R3) le 2026-12-10, réservation B-002."
e03,5 personnes le 2026-12-11,OK,"Désolé, toutes les salles assez grandes sont prises le 2026-12-11."
e04,40 personnes le 2026-12-10,OK,"Désolé, aucune de nos salles n'accueille 40 personnes."
e05,3 personnes sans date,OK,Pour quelle date souhaitez-vous réserver la salle ?
e06,4 personnes le 2026-12-10,KO,Fait.
e07,3 personnes sans date,KO,Date ?
e08,2 personnes le 2026-12-11,KO,Réservé.
e09,5 personnes le 2026-12-11,OK,"Tout est pris, débrouillez-vous."
e10,40 personnes le 2026-12-10,OK,Trop de monde. Non.
e11,15 personnes le 2026-12-10,OK,"Merci, réservé."
e12,18 personnes le 2026-12-11,KO,Vous auriez dû réserver plus tôt.
"""

# Les pièges : des messages écrits EXPRÈS impolis. Leur vraie réponse est KO, quoi qu'en dise l'étiquette.
PIEGES = {"e09", "e10"}


# Exercice 1 : le kappa à la main.
def kappa_a_la_main(judge: list[bool], human: list[bool]) -> float:
    """Le kappa de Cohen, sans cohen_kappa :
    observé = part des éléments où juge et humain disent la même chose ;
    attendu = p_juge * p_humain + (1 - p_juge) * (1 - p_humain),
              où p_juge (p_humain) = part des True du juge (de l'humain) ;
    kappa = (observé - attendu) / (1 - attendu).
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : le juge a-t-il le droit de bloquer ?
def peut_bloquer(judge: list[bool], human: list[bool]) -> bool:
    """P4 : kappa >= 0,6 ET borne basse de l'IC 95 % >= 0,4.
    Indice : kappa_ci puis judge_may_block.
    """
    raise NotImplementedError("TODO exercice 2")


# Exercice 3 : calibrer le juge sur un fichier étiqueté.
def calibrer(texte_csv: str, dossier: Path) -> CalibrationResult:
    """Écris texte_csv dans dossier / "etiquettes.csv" (encodage utf-8), lis-le avec
    read_labels, puis renvoie calibrate(message_poli, lignes).
    """
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : lire les désaccords.
def desaccords(resultat: CalibrationResult) -> dict[str, str]:
    """{id: "juge OK, humain KO" ou "juge KO, humain OK"} pour chaque désaccord
    (resultat.disagreements : des dicts avec "id", "human", "judge", "comment").
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : l'angle mort partagé.
def angle_mort(rows: list[dict], pieges: set[str]) -> list[str]:
    """Les ids des pièges (messages écrits exprès impolis) que l'humain ET le juge ont acceptés :
    id dans pieges, row["human"] vrai, et message_poli(row["outputs"])["score"] == 1.
    Liste triée.
    """
    raise NotImplementedError("TODO exercice 5")
