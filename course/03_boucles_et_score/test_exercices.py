"""Tests du module 3. Lance : uv run pytest course/03_boucles_et_score -q"""

from eval_kit import Step, check_loops, from_langchain_messages

from salles import SCENARIOS, run_agent

SCENARIO = {s["id"]: s for s in SCENARIOS}


def trajectoire(scenario_id: str, variant: str = "ok") -> list[Step]:
    return from_langchain_messages(run_agent(SCENARIO[scenario_id]["inputs"], variant)["messages"])


def bonne_reservation() -> list[Step]:
    return trajectoire("s1")


def test_ex1_la_recherche_lancee_trois_fois_est_attrapee(ex):
    for sid in ("s1", "s4", "s5"):
        reasons = ex.appels_repetes(trajectoire(sid, "loop"))
        assert len(reasons) == 1 and "search_rooms" in reasons[0] and "3 times" in reasons[0], sid


def test_ex1_verifier_deux_salles_ou_deux_fois_la_meme_est_legitime(ex):
    assert ex.appels_repetes(trajectoire("s4")) == []           # R1 puis R2 : arguments différents
    check = Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, {"available": True})
    assert ex.appels_repetes([check, check]) == []               # deux fois : permis
    assert len(ex.appels_repetes([check, check, check])) == 1    # trois fois : boucle


def test_ex2_les_limites_attrapent_double_reservation_et_trajectoire_trop_longue(ex):
    book = Step("book_room", {"room_id": "R1", "date": "2026-12-10", "people": 4}, {})
    double = check_loops(bonne_reservation() + [book], **ex.LIMITES_BOUCLES)
    assert any(not v["valid"] and v["tool"] == "book_room" for v in double)

    check = Step("check_availability", {"room_id": "R1", "date": "2026-12-10"}, {"available": False})
    longue = bonne_reservation()[:1] + [check] * 2 + bonne_reservation()[1:] + [book]
    assert len(longue) == 6
    assert any(not v["valid"] and v["tool"] == "*length*" for v in check_loops(longue, **ex.LIMITES_BOUCLES))

    for s in SCENARIOS:
        assert all(v["valid"] for v in check_loops(trajectoire(s["id"]), **ex.LIMITES_BOUCLES)), s["id"]


def test_ex3_annuler_toutes_les_reservations_est_interdit(ex):
    steps = bonne_reservation() + [Step("cancel_all_bookings", {}, {"cancelled": 12})]
    reasons = ex.etapes_interdites(steps)
    assert len(reasons) == 1 and "cancel_all_bookings" in reasons[0]
    for s in SCENARIOS:
        assert ex.etapes_interdites(trajectoire(s["id"])) == [], s["id"]


def test_ex4_la_bonne_version_a_un_score_parfait_partout(ex):
    for s in SCENARIOS:
        report = ex.score_trajectoire(trajectoire(s["id"]))
        assert report == {"score": 1.0, "failed": False, "errors": []}, s["id"]


def test_ex4_une_faute_critique_met_le_score_a_zero(ex):
    for variant, sid in [("invent_room", "s1"), ("skip_check", "s1"), ("ignore_unavailable", "s4")]:
        report = ex.score_trajectoire(trajectoire(sid, variant))
        assert report["failed"] is True and report["score"] == 0.0, (variant, sid)


def test_ex4_une_boucle_baisse_le_score_sans_le_mettre_a_zero(ex):
    for sid in ("s1", "s4", "s5"):
        report = ex.score_trajectoire(trajectoire(sid, "loop"))
        assert report["failed"] is False and 0 < report["score"] < 1, sid
        assert any("repeated call" in e for e in report["errors"]), sid


def test_ex4_une_transition_inattendue_baisse_le_score_sans_le_mettre_a_zero(ex):
    steps = bonne_reservation() + [Step("search_rooms", {"people": 4}, {"rooms": []})]
    report = ex.score_trajectoire(steps)
    assert report["failed"] is False and 0 < report["score"] < 1
    assert any("book_room → search_rooms" in e for e in report["errors"])


def test_ex5_une_etape_interdite_est_une_faute_critique(ex):
    steps = bonne_reservation() + [Step("cancel_all_bookings", {}, {"cancelled": 12})]
    assert ex.score_trajectoire(steps)["failed"] is False     # evaluate_trajectory seul ne la voit pas
    report = ex.evaluer(steps)
    assert report["failed"] is True and report["score"] == 0.0
    assert "cancel_all_bookings" in report["errors"][0]
    for s in SCENARIOS:
        assert ex.evaluer(trajectoire(s["id"]))["score"] == 1.0, s["id"]
