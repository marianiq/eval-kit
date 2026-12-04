"""Tests du module 4. Lance : uv run pytest course/04_evaluateurs -q"""

from eval_kit import Step
from eval_kit.online import reference_free

from salles import SCENARIOS

SCENARIO = {s["id"]: s for s in SCENARIOS}


def sortie(ex, scenario_id: str, variant: str = "ok") -> dict:
    return ex.target(SCENARIO[scenario_id]["inputs"], variant)


def test_ex1_la_cible_renvoie_exactement_les_cles_attendues(ex):
    outputs = sortie(ex, "s1")
    assert set(outputs) == {"decision", "room_id", "tools", "steps", "tokens", "message"}
    assert outputs["decision"] == "booked" and outputs["room_id"] == "R1"
    assert outputs["tools"] == ["search_rooms", "check_availability", "book_room"]
    steps = [Step(**s) for s in outputs["steps"]]             # des dicts, reconstructibles
    assert steps[1].arguments == {"room_id": "R1", "date": "2026-12-10"}
    assert isinstance(outputs["tokens"], int) and isinstance(outputs["message"], str)
    assert ex.target(SCENARIO["s6"]["inputs"])["tools"] == []  # variant "ok" par défaut


def test_ex2_decision_et_salle_comparent_a_la_reference(ex):
    for s in SCENARIOS:
        outputs = sortie(ex, s["id"])
        assert ex.decision_correcte(outputs, s["outputs"]) is True, s["id"]
        assert ex.salle_correcte(outputs, s["outputs"]) is True, s["id"]
    assert ex.salle_correcte(sortie(ex, "s1", "invent_room"), SCENARIO["s1"]["outputs"]) is False
    assert ex.decision_correcte(sortie(ex, "s4", "ignore_unavailable"), SCENARIO["s4"]["outputs"]) is False


def test_ex3_outils_corrects_explique_son_score(ex):
    for s in SCENARIOS:
        result = ex.outils_corrects(sortie(ex, s["id"]), s["outputs"])
        assert result["key"] == "outils_corrects" and result["score"], s["id"]
    result = ex.outils_corrects(sortie(ex, "s1", "loop"), SCENARIO["s1"]["outputs"])
    assert set(result) == {"key", "score", "comment"} and not result["score"]
    assert "check_availability" in result["comment"]          # la liste attendue est montrée


def test_ex4_trajectoire_note_le_chemin_sans_reference(ex):
    for s in SCENARIOS:
        result = ex.trajectoire(sortie(ex, s["id"]))
        assert result == {"key": "trajectoire", "score": 1.0, "comment": "trajectoire valide"}, s["id"]
    invent = ex.trajectoire(sortie(ex, "s1", "invent_room"))
    assert invent["score"] == 0.0 and "R9" in invent["comment"]
    assert 0 < ex.trajectoire(sortie(ex, "s1", "loop"))["score"] < 1


def test_ex4_date_respectee_lit_les_inputs_et_attrape_la_date_inventee(ex):
    for s in SCENARIOS:
        assert ex.date_respectee(s["inputs"], sortie(ex, s["id"]))["score"], s["id"]
    result = ex.date_respectee(SCENARIO["s6"]["inputs"], sortie(ex, "s6", "guess_date"))
    assert result["key"] == "date_respectee" and not result["score"]
    # sans référence : ces deux-là peuvent tourner en production, pas les trois autres
    assert reference_free(ex.trajectoire) and reference_free(ex.date_respectee)
    assert not any(reference_free(e) for e in (ex.decision_correcte, ex.salle_correcte, ex.outils_corrects))


def test_ex5_la_bonne_version_a_tout_juste(ex):
    scores = ex.evaluer_localement("ok")
    assert set(scores) == {s["id"] for s in SCENARIOS}
    for sid, par_evaluateur in scores.items():
        assert par_evaluateur == {"decision_correcte": 1.0, "salle_correcte": 1.0, "outils_corrects": 1.0,
                                  "trajectoire": 1.0, "date_respectee": 1.0}, sid


def test_ex5_piege_date_inventee_le_chemin_semble_parfait(ex):
    s6 = ex.evaluer_localement("guess_date")["s6"]
    assert s6["trajectoire"] == 1.0                     # le chemin seul ne voit rien
    assert s6["decision_correcte"] == 0.0               # la référence le voit
    assert s6["date_respectee"] == 0.0                  # les inputs aussi, sans référence


def test_ex5_piege_bonnes_reponses_mauvais_chemin(ex):
    scores = ex.evaluer_localement("skip_check")
    assert sum(s["decision_correcte"] for s in scores.values()) >= 6   # presque tout « juste »
    for sid in ("s1", "s2", "s3", "s7"):
        assert scores[sid]["decision_correcte"] == 1.0, sid           # bonne décision…
        assert scores[sid]["trajectoire"] == 0.0, sid                 # …par un chemin interdit
