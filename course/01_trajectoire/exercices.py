"""Module 1 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from eval_kit import END, START, Step, check_transitions, from_langchain_messages

from salles import run_agent


# Exercice 1 : construire une trajectoire à la main.
def trajectoire_reservation() -> list[Step]:
    """La trajectoire d'une bonne réservation de R1 le 2026-12-10 pour 4 personnes :
    search_rooms(people=4) -> check_availability(room_id="R1", date="2026-12-10")
    -> book_room(room_id="R1", date="2026-12-10", people=4).
    Les résultats : {"rooms": [...]} (mets une liste vide), {"available": True},
    {"booking_id": "B-001"}.
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : utiliser l'adaptateur sur le vrai agent du cours.
def outils_appeles(request: dict, variant: str = "ok") -> list[str]:
    """Lance run_agent(request, variant) et renvoie les noms des outils appelés, dans l'ordre.
    Indice : from_langchain_messages(result["messages"]).
    """
    raise NotImplementedError("TODO exercice 2")


# Exercice 3 : écrire la carte des transitions de l'agent de salles.
# Chemins normaux : demander la date sans outil ; chercher puis s'arrêter (aucune salle) ;
# chercher, vérifier une ou plusieurs salles, puis réserver ou s'arrêter (tout est pris).
# Après une réservation, l'agent s'arrête.
TRANSITIONS = {
    # TODO exercice 3
}


# Exercice 4 : les transitions fautives d'une trajectoire.
def transitions_fautives(steps: list[Step]) -> list[str]:
    """Les raisons ("reason") de chaque transition interdite selon TRANSITIONS."""
    raise NotImplementedError("TODO exercice 4")
