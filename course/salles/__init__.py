"""Sujet du cours : un agent (simulé) qui réserve des salles de réunion.

    from salles import run_agent, SCENARIOS
    result = run_agent({"people": 4, "date": "2026-12-10"})            # la bonne version
    result = run_agent({"people": 4, "date": "2026-12-10"}, "skip_check")  # une version sabotée
"""

from salles.agent import VARIANTS, run_agent
from salles.data import ROOMS, SCENARIOS
from salles.tools import book_room, check_availability, search_rooms

__all__ = ["ROOMS", "SCENARIOS", "VARIANTS", "book_room", "check_availability", "run_agent", "search_rooms"]
