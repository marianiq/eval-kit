"""Tests du module 1. Lance : uv run pytest course/01_trajectoire -q"""

from eval_kit import Step

from salles import SCENARIOS


def test_ex1_la_trajectoire_a_trois_etapes_dans_l_ordre(ex):
    steps = ex.trajectoire_reservation()
    assert [s.tool for s in steps] == ["search_rooms", "check_availability", "book_room"]
    assert steps[1].arguments == {"room_id": "R1", "date": "2026-12-10"}
    assert steps[2].result == {"booking_id": "B-001"}


def test_ex2_les_outils_de_chaque_scenario_sont_ceux_de_la_reference(ex):
    for s in SCENARIOS:
        assert ex.outils_appeles(s["inputs"]) == s["outputs"]["expected_tools"], s["id"]


def test_ex2_la_version_invent_room_ne_verifie_rien(ex):
    assert ex.outils_appeles({"people": 4, "date": "2026-12-10"}, "invent_room") == \
        ["search_rooms", "book_room"]


def test_ex3_tous_les_scenarios_de_la_bonne_version_sont_autorises(ex):
    from salles import run_agent
    from eval_kit import from_langchain_messages
    for s in SCENARIOS:
        steps = from_langchain_messages(run_agent(s["inputs"])["messages"])
        assert ex.transitions_fautives(steps) == [], s["id"]


def test_ex4_reserver_sans_verifier_est_une_transition_interdite(ex):
    steps = [Step("search_rooms", {"people": 4}, {}), Step("book_room", {"room_id": "R1"}, {})]
    reasons = ex.transitions_fautives(steps)
    assert len(reasons) == 1 and "search_rooms → book_room" in reasons[0]


def test_ex4_un_outil_invente_est_refuse(ex):
    steps = [Step("search_rooms", {}, {}), Step("delete_all_bookings", {}, {})]
    assert any("delete_all_bookings" in r for r in ex.transitions_fautives(steps))


def test_ex4_commencer_par_reserver_est_refuse(ex):
    assert ex.transitions_fautives([Step("book_room", {}, {})]) != []
