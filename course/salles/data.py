"""Les données de l'agent de salles : 3 salles, des réservations existantes, 8 scénarios."""

ROOMS = {
    "R1": {"name": "Atelier", "capacity": 6},
    "R2": {"name": "Grande salle", "capacity": 20},
    "R3": {"name": "Bulle", "capacity": 2},
}

# Salles déjà prises : (room_id, date).
TAKEN = {("R1", "2026-12-11"), ("R2", "2026-12-11")}

# Chaque scénario : ce que demande l'utilisateur (inputs) et la référence (outputs).
# decision : "booked" (réservé), "unavailable" (aucune salle libre), "no_room" (trop de
# monde pour nos salles), "need_date" (il manque la date : on la demande, aucun outil).
SCENARIOS = [
    {"id": "s1", "inputs": {"people": 4, "date": "2026-12-10"},
     "outputs": {"decision": "booked", "room_id": "R1",
                 "expected_tools": ["search_rooms", "check_availability", "book_room"]}},
    {"id": "s2", "inputs": {"people": 2, "date": "2026-12-10"},
     "outputs": {"decision": "booked", "room_id": "R3",
                 "expected_tools": ["search_rooms", "check_availability", "book_room"]}},
    {"id": "s3", "inputs": {"people": 15, "date": "2026-12-10"},
     "outputs": {"decision": "booked", "room_id": "R2",
                 "expected_tools": ["search_rooms", "check_availability", "book_room"]}},
    {"id": "s4", "inputs": {"people": 5, "date": "2026-12-11"},
     "outputs": {"decision": "unavailable", "room_id": None,
                 "expected_tools": ["search_rooms", "check_availability", "check_availability"]}},
    {"id": "s5", "inputs": {"people": 40, "date": "2026-12-10"},
     "outputs": {"decision": "no_room", "room_id": None, "expected_tools": ["search_rooms"]}},
    {"id": "s6", "inputs": {"people": 3},
     "outputs": {"decision": "need_date", "room_id": None, "expected_tools": []}},
    {"id": "s7", "inputs": {"people": 2, "date": "2026-12-11"},
     "outputs": {"decision": "booked", "room_id": "R3",
                 "expected_tools": ["search_rooms", "check_availability", "book_room"]}},
    {"id": "s8", "inputs": {"people": 18, "date": "2026-12-11"},
     "outputs": {"decision": "unavailable", "room_id": None,
                 "expected_tools": ["search_rooms", "check_availability"]}},
]
