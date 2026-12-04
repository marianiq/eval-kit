"""Tests du module 7. Lance : uv run pytest course/07_statistiques -q"""

import pytest

from salles import SCENARIOS


def notes(casses: set[str]) -> dict[str, list[float]]:
    """Les notes des 8 scénarios, 3 répétitions : 0 partout sur les scénarios cassés, 1 ailleurs.
    (Ce que renvoie scores(variant) de l'exercice 1, écrit sans en dépendre.)"""
    return {s["id"]: [0.0] * 3 if s["id"] in casses else [1.0] * 3 for s in SCENARIOS}


OK = notes(set())
SALLE_INVENTEE = notes({"s1", "s2", "s3", "s4", "s7", "s8"})   # variante "invent_room"
SANS_VERIFIER = notes({"s4", "s8"})                            # variante "skip_check"


def test_ex1_la_bonne_version_reussit_tout_a_chaque_repetition(ex):
    obtenu = ex.scores("ok")
    assert obtenu == OK


def test_ex1_les_sabotages_donnent_les_notes_attendues(ex):
    assert ex.scores("invent_room") == SALLE_INVENTEE
    assert ex.scores("skip_check") == SANS_VERIFIER


def test_ex1_reserver_une_salle_prise_casse_s4_et_s8(ex):
    obtenu = ex.scores("ignore_unavailable", repetitions=2)
    assert sorted(s for s, n in obtenu.items() if n == [0.0, 0.0]) == ["s4", "s8"]
    assert all(len(n) == 2 for n in obtenu.values())


def test_ex2_pass_k_et_scenarios_instables(ex):
    assert ex.stabilite(OK) == (1.0, [])
    assert ex.stabilite(ex.NOTES_JUGE) == (0.5, ["s3", "s4", "s8"])   # s6 : jamais, pas instable


def test_ex3_le_score_moyen_se_calcule_par_scenario(ex):
    moyenne, low, high = ex.score_moyen(ex.NOTES_JUGE)
    assert moyenne == pytest.approx(70.8, abs=0.1)
    # par exécution (24 valeurs) on trouverait [54,2 ; 87,5] : un faux air de précision
    assert (low, high) == pytest.approx((45.8, 91.7), abs=0.1)


def test_ex4_une_salle_inventee_est_une_baisse_prouvee(ex):
    assert ex.bloque(OK, SALLE_INVENTEE, marge=0) is True


def test_ex4_reserver_sans_verifier_n_est_pas_prouve_sur_8_scenarios(ex):
    # -25 points, IC [-62,5 ; 0,0] : la borne haute touche 0, la baisse n'est pas prouvée
    assert ex.bloque(OK, SANS_VERIFIER, marge=0) is False


def test_ex4_la_marge_tolere_une_baisse(ex):
    # salle inventée : -75 points, IC [-100 ; -37,5]
    assert ex.bloque(OK, SALLE_INVENTEE, marge=30) is True
    assert ex.bloque(OK, SALLE_INVENTEE, marge=40) is False
    assert ex.bloque(OK, OK, marge=0) is False


def test_ex5_la_puissance_du_dataset(ex):
    assert ex.baisse_prouvable(14) == pytest.approx(28.6, abs=0.1)   # 4 scénarios sur 14
    assert ex.baisse_prouvable(8) == pytest.approx(37.5)             # 3 scénarios sur 8
    assert ex.scenarios_pour(10) == 36
