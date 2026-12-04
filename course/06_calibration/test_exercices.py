"""Tests du module 6. Lance : uv run pytest course/06_calibration -q"""

from eval_kit.calibration import calibrate, read_labels
from eval_kit.stats import cohen_kappa


def etiquettes(n: int, erreurs: int) -> tuple[list[bool], list[bool]]:
    """n verdicts humains (moitié OK, moitié KO) et un juge qui se trompe sur les `erreurs` premiers."""
    humain = [i % 2 == 0 for i in range(n)]
    juge = [not h if i < erreurs else h for i, h in enumerate(humain)]
    return juge, humain


def test_ex1_le_kappa_a_la_main_est_celui_d_eval_kit(ex):
    for juge, humain in [etiquettes(20, 3), etiquettes(80, 10),
                         ([True, True, False, True], [True, False, False, True])]:
        assert abs(ex.kappa_a_la_main(juge, humain) - cohen_kappa(juge, humain)) < 1e-9


def test_ex1_un_juge_qui_dit_toujours_oui_a_un_kappa_nul(ex):
    humain = [True] * 9 + [False]
    juge = [True] * 10
    accord_brut = sum(j == h for j, h in zip(juge, humain)) / 10
    assert accord_brut == 0.9                        # 90 % d'accord… sans rien regarder
    assert abs(ex.kappa_a_la_main(juge, humain)) < 1e-9


def test_ex2_meme_taux_d_erreur_20_etiquettes_ne_suffisent_pas(ex):
    assert ex.peut_bloquer(*etiquettes(20, 3)) is False     # kappa 0,70 mais borne basse 0,34
    assert ex.peut_bloquer(*etiquettes(40, 6)) is True      # kappa 0,70, borne basse 0,45


def test_ex2_un_kappa_indefini_ne_bloque_jamais(ex):
    assert ex.peut_bloquer([True] * 30, [True] * 30) is False


def test_ex3_la_calibration_lit_les_12_etiquettes(ex, tmp_path):
    r = ex.calibrer(ex.ETIQUETTES_CSV, tmp_path)
    assert r.n == 12 and (tmp_path / "etiquettes.csv").exists()
    assert round(r.kappa, 3) == 0.625
    assert (r.both_ok, r.both_ko, r.judge_ok_human_ko, r.judge_ko_human_ok) == (7, 3, 1, 1)


def test_ex3_kappa_correct_mais_trop_peu_d_etiquettes(ex, tmp_path):
    r = ex.calibrer(ex.ETIQUETTES_CSV, tmp_path)
    assert r.kappa >= 0.6 and r.low < 0.4 and r.may_block is False


def test_ex4_les_deux_desaccords(ex, tmp_path):
    r = ex.calibrer(ex.ETIQUETTES_CSV, tmp_path)
    assert ex.desaccords(r) == {"e11": "juge KO, humain OK", "e12": "juge OK, humain KO"}


def lignes(ex, tmp_path) -> list[dict]:
    """Les 12 lignes étiquetées, lues sans passer par ton exercice 3."""
    chemin = tmp_path / "labels.csv"
    chemin.write_text(ex.ETIQUETTES_CSV, encoding="utf-8")
    return read_labels(chemin)


def test_ex5_l_angle_mort_partage(ex, tmp_path):
    rows = lignes(ex, tmp_path)
    assert ex.angle_mort(rows, ex.PIEGES) == ["e09", "e10"]


def test_ex5_le_kappa_ne_voyait_pas_l_angle_mort(ex, tmp_path):
    rows = lignes(ex, tmp_path)
    avant = calibrate(ex.message_poli, rows)
    for row in rows:
        if row["id"] in ex.PIEGES:
            row["human"] = False                     # la vérité des pièges : impolis
    apres = calibrate(ex.message_poli, rows)
    assert ex.angle_mort(rows, ex.PIEGES) == []      # l'humain corrigé ne les accepte plus
    assert apres.kappa < avant.kappa                 # 0,625 -> 0,333 : l'accord était trompeur
