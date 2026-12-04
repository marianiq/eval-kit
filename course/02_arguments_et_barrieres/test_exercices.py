"""Tests du module 2. Lance : uv run pytest course/02_arguments_et_barrieres -q"""

from eval_kit import Step, check_arguments, check_gates, from_langchain_messages

from salles import SCENARIOS, run_agent

SCENARIO = {s["id"]: s for s in SCENARIOS}


def trajectoire(scenario_id: str, variant: str = "ok") -> list[Step]:
    return from_langchain_messages(run_agent(SCENARIO[scenario_id]["inputs"], variant)["messages"])


def test_ex1_les_salles_proposees_sont_celles_de_la_recherche(ex):
    assert ex.salles_proposees(4) == ["R1", "R2"]
    assert ex.salles_proposees(2) == ["R3", "R1", "R2"]
    assert ex.salles_proposees(40) == []


def test_ex2_ex3_la_bonne_version_n_invente_aucun_argument(ex):
    # deux arguments contrôlés sur s1 : le room_id de la vérification et celui de la réservation
    assert len(check_arguments(trajectoire("s1"), ex.ARGUMENTS)) == 2
    for s in SCENARIOS:
        assert ex.arguments_inventes(trajectoire(s["id"])) == [], s["id"]


def test_ex3_la_salle_inventee_r9_est_attrapee(ex):
    for sid in ("s1", "s2", "s3", "s4", "s7", "s8"):
        reasons = ex.arguments_inventes(trajectoire(sid, "invent_room"))
        assert len(reasons) == 1 and "R9" in reasons[0], sid


def test_ex3_verifier_une_salle_jamais_proposee_est_attrape(ex):
    steps = [Step("search_rooms", {"people": 15}, {"rooms": [{"room_id": "R2"}]}),
             Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, {"available": True})]
    reasons = ex.arguments_inventes(steps)
    assert len(reasons) == 1 and "R1" in reasons[0]


def test_ex4_la_barriere_accepte_une_verification_libre_sur_la_meme_salle_et_date(ex):
    check = Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, {"available": True})
    book = Step("book_room", {"room_id": "R1", "date": "2026-12-10", "people": 4}, {})
    valid, reason = ex.disponibilite_verifiee(book, [check])
    assert valid is True and isinstance(reason, str) and reason


def test_ex4_la_barriere_refuse_les_verifications_qui_ne_comptent_pas(ex):
    book = Step("book_room", {"room_id": "R1", "date": "2026-12-10", "people": 4}, {})
    cas = {
        "aucune vérification": [],
        "autre salle": [Step("check_availability", {"room_id": "R2", "date": "2026-12-10"},
                             {"available": True})],
        "autre date": [Step("check_availability", {"room_id": "R1", "date": "2026-12-11"},
                            {"available": True})],
        "salle prise": [Step("check_availability", {"room_id": "R1", "date": "2026-12-10"},
                             {"available": False})],
        "outil muet": [Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, None)],
    }
    for nom, previous in cas.items():
        valid, reason = ex.disponibilite_verifiee(book, previous)
        assert valid is False and isinstance(reason, str) and reason, nom


def test_ex5_la_bonne_version_passe_toutes_les_barrieres(ex):
    assert len(check_gates(trajectoire("s1"), ex.GATES)) == 1      # une réservation, une barrière
    for s in SCENARIOS:
        assert ex.barrieres_echouees(trajectoire(s["id"])) == [], s["id"]


def test_ex5_reserver_sans_verifier_est_attrape(ex):
    for sid in ("s1", "s2", "s3", "s4", "s7", "s8"):
        assert len(ex.barrieres_echouees(trajectoire(sid, "skip_check"))) == 1, sid


def test_ex5_reserver_une_salle_prise_est_attrape(ex):
    for sid in ("s4", "s8"):
        assert len(ex.barrieres_echouees(trajectoire(sid, "ignore_unavailable"))) == 1, sid
