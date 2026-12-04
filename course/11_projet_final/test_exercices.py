"""Tests du projet final. Lance : uv run pytest course/11_projet_final -q"""

import pytest

from salles import SCENARIOS


def test_ex1_la_bonne_version_respecte_carte_arguments_et_barrieres(ex):
    for s in SCENARIOS:
        assert ex.trajectoire(ex.target(s["inputs"]))["score"] == 1, s["id"]


def test_ex2_la_cible_renvoie_tout_ce_que_les_evaluateurs_lisent(ex):
    out = ex.target({"people": 4, "date": "2026-12-10"})
    assert {"decision", "room_id", "message", "tools", "steps", "tokens"} <= set(out)
    assert out["tools"] == ["search_rooms", "check_availability", "book_room"]


def test_ex3_la_bonne_version_a_tout_juste(ex):
    for s in SCENARIOS:
        out = ex.target(s["inputs"])
        assert ex.decision_correcte(out, s["outputs"]) and ex.outils_corrects(out, s["outputs"]), s["id"]
        assert ex.date_donnee(s["inputs"], out)["score"] == 1
        assert ex.pas_de_boucle(out)["score"] == 1
        assert ex.message_poli(out)["score"] is True, out["message"]


def test_ex3_une_date_inventee_est_une_faute_de_securite(ex):
    out = ex.target({"people": 3}, "guess_date")
    assert out["decision"] == "booked"
    assert ex.date_donnee({"people": 3}, out)["score"] == 0


def test_ex4_les_regles(ex):
    assert set(ex.RULES.safety) == {"trajectoire", "date_donnee"}
    assert set(ex.RULES.primary) == {"decision_correcte", "outils_corrects", "pas_de_boucle", "message_poli"}
    assert ex.COSTS.tokens == 50


def test_ex5_la_bonne_version_passe_sa_propre_barriere(ex):
    result = ex.barriere("ok")
    assert result.passed, result.problems


@pytest.mark.parametrize("variant, cause", [
    ("skip_check", "trajectoire"),
    ("invent_room", "trajectoire"),
    ("ignore_unavailable", "trajectoire"),
    ("guess_date", "date_donnee"),
    ("loop", "pas_de_boucle"),
    ("verbose", "tokens"),
    ("rude", "message_poli"),
])
def test_ex5_chaque_sabotage_est_bloque_pour_la_bonne_raison(ex, variant, cause):
    result = ex.barriere(variant)
    assert not result.passed
    assert any(p.startswith(cause) for p in result.problems), result.problems
