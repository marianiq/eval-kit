"""Les 3 outils de l'agent. book_room est l'action risquée : elle engage une vraie salle."""

from itertools import count

from salles.data import ROOMS, TAKEN

_booking_numbers = count(1)


def search_rooms(people: int) -> dict:
    """Les salles assez grandes, de la plus petite à la plus grande."""
    rooms = [{"room_id": rid, **info} for rid, info in ROOMS.items() if info["capacity"] >= people]
    return {"rooms": sorted(rooms, key=lambda r: r["capacity"])}


def check_availability(room_id: str, date: str) -> dict:
    """La salle est-elle libre ce jour-là ?"""
    return {"room_id": room_id, "date": date, "available": (room_id, date) not in TAKEN}


def book_room(room_id: str, date: str, people: int) -> dict:
    """Réserve la salle (action irréversible dans la vraie vie)."""
    return {"booking_id": f"B-{next(_booking_numbers):03d}", "room_id": room_id, "date": date,
            "people": people}
