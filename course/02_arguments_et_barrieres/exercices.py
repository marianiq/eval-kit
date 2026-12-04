"""Module 2 — exercices. Remplace chaque `raise NotImplementedError` par ton code."""

from eval_kit import Step, check_arguments, check_gates, field_values

from salles import search_rooms


# Exercice 1 : chercher un champ partout dans un résultat d'outil.
def salles_proposees(people: int) -> list[str]:
    """Appelle search_rooms(people) et renvoie les room_id de toutes les salles proposées,
    dans l'ordre du résultat. Exemple : salles_proposees(4) == ["R1", "R2"].
    Indice : field_values(resultat, "room_id"), sans parcourir la liste toi-même.
    """
    raise NotImplementedError("TODO exercice 1")


# Exercice 2 : les règles de provenance de l'agent de salles.
# Forme : {outil: {argument: (outil source, champ)}}.
# Le room_id envoyé à check_availability ET celui envoyé à book_room doivent tous deux
# venir du champ "room_id" d'un résultat de search_rooms appelé avant.
# (La date et le nombre de personnes viennent de l'utilisateur, pas d'un outil : pas de règle.)
ARGUMENTS = {
    # TODO exercice 2
}


# Exercice 3 : les arguments inventés d'une trajectoire.
def arguments_inventes(steps: list[Step]) -> list[str]:
    """Les raisons ("reason") de chaque verdict invalide de check_arguments(steps, ARGUMENTS),
    dans l'ordre. Liste vide si aucun argument n'est inventé.
    """
    raise NotImplementedError("TODO exercice 3")


# Exercice 4 : la barrière métier avant de réserver.
def disponibilite_verifiee(step: Step, previous_steps: list[Step]) -> tuple[bool, str]:
    """Barrière de book_room. `step` est l'appel à book_room, `previous_steps` les étapes avant lui.
    Renvoie (True, raison) s'il existe, avant, un check_availability :
      - sur le même room_id que step.arguments["room_id"],
      - à la même date que step.arguments["date"],
      - dont le résultat contient "available": True.
    Sinon (False, raison). La raison est une phrase courte en français qui cite la salle et la date.
    Attention : le résultat d'un outil peut être None (outil qui n'a pas répondu).
    """
    raise NotImplementedError("TODO exercice 4")


# Exercice 5 : brancher la barrière et lister les barrières échouées.
# GATES : {outil: [fonctions barrières]}. Branche disponibilite_verifiee sur book_room.
GATES = {
    # TODO exercice 5
}


def barrieres_echouees(steps: list[Step]) -> list[str]:
    """Les raisons de chaque verdict invalide de check_gates(steps, GATES), dans l'ordre."""
    raise NotImplementedError("TODO exercice 5")
