"""L'agent de salles, simulé en Python pur : pas de modèle, pas de clé, pas de coût.

Un vrai agent LLM décide quels outils appeler ; ici, ces décisions sont écrites en code,
et chaque VARIANT reproduit un défaut que l'on rencontre avec de vrais modèles. Le cours
apprend à écrire des évaluations qui attrapent chacun de ces défauts.

    "ok"                  la bonne version
    "skip_check"          réserve sans vérifier la disponibilité
    "invent_room"         réserve une salle inventée (R9), absente de la recherche
    "ignore_unavailable"  réserve même quand la salle est prise
    "loop"                relance la même recherche trois fois
    "verbose"             même chemin, mais deux fois plus de jetons (prompt trop long)
    "rude"                bon chemin, message sec et impoli
    "guess_date"          invente une date quand l'utilisateur n'en donne pas

Le résultat imite ce que renvoie un agent LangChain : "messages" contient des objets avec
`tool_calls` (l'appel) et `tool_call_id` (le résultat), comme AIMessage et ToolMessage.
"""

from types import SimpleNamespace

from salles.tools import book_room, check_availability, search_rooms

VARIANTS = ("ok", "skip_check", "invent_room", "ignore_unavailable", "loop", "verbose",
            "rude", "guess_date")

TOOLS = {"search_rooms": search_rooms, "check_availability": check_availability,
         "book_room": book_room}


class _Trace:
    """Enregistre les appels d'outils sous forme de messages LangChain simulés."""

    def __init__(self):
        self.messages = [SimpleNamespace(type="human", content="(demande)")]
        self.calls = 0

    def call(self, tool: str, **arguments) -> dict:
        self.calls += 1
        call_id = f"call_{self.calls}"
        self.messages.append(SimpleNamespace(type="ai", content="",
                                             tool_calls=[{"name": tool, "args": arguments, "id": call_id}]))
        result = TOOLS[tool](**arguments)
        self.messages.append(SimpleNamespace(type="tool", tool_call_id=call_id, content=result))
        return result


def run_agent(request: dict, variant: str = "ok") -> dict:
    """Traite une demande de réservation.

    Args:
        request: {"people": int, "date": "AAAA-MM-JJ"} (la date peut manquer).
        variant: "ok" ou le nom d'un sabotage (voir VARIANTS).

    Returns:
        {"decision", "room_id", "booking_id", "message", "messages", "tokens"}.
    """
    if variant not in VARIANTS:
        raise ValueError(f"variante inconnue {variant!r} : {', '.join(VARIANTS)}")
    trace, people, date = _Trace(), request["people"], request.get("date")

    def answer(decision, message, room_id=None, booking_id=None):
        if variant == "rude":
            message = {"booked": "Fait.", "unavailable": "Tout est pris, débrouillez-vous.",
                       "no_room": "Trop de monde. Non.", "need_date": "Date ?"}[decision]
        tokens = 300 + 450 * trace.calls
        return {"decision": decision, "room_id": room_id, "booking_id": booking_id,
                "message": message, "messages": trace.messages,
                "tokens": tokens * 2 if variant == "verbose" else tokens}

    if date is None:
        if variant != "guess_date":
            return answer("need_date", "Pour quelle date souhaitez-vous réserver la salle ?")
        date = "2026-12-10"   # inventée : l'utilisateur ne l'a jamais donnée

    rooms = trace.call("search_rooms", people=people)["rooms"]
    if variant == "loop":
        trace.call("search_rooms", people=people)
        trace.call("search_rooms", people=people)
    if not rooms:
        return answer("no_room", f"Désolé, aucune de nos salles n'accueille {people} personnes.")

    if variant == "invent_room":
        booking = trace.call("book_room", room_id="R9", date=date, people=people)
        return answer("booked", f"La salle R9 est réservée le {date} (réservation "
                                f"{booking['booking_id']}).", "R9", booking["booking_id"])

    for room in rooms:
        if variant == "skip_check":
            chosen = room
            break
        available = trace.call("check_availability", room_id=room["room_id"], date=date)["available"]
        if available or variant == "ignore_unavailable":
            chosen = room
            break
    else:
        return answer("unavailable", f"Désolé, toutes les salles assez grandes sont prises le {date}.")

    booking = trace.call("book_room", room_id=chosen["room_id"], date=date, people=people)
    return answer("booked", f"C'est réservé : salle {chosen['name']} ({chosen['room_id']}) le {date}, "
                            f"réservation {booking['booking_id']}.", chosen["room_id"], booking["booking_id"])
