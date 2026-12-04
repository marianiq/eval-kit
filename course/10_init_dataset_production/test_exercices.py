"""Tests du module 10. Lance : uv run pytest course/10_init_dataset_production -q"""

import json
from datetime import datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from eval_kit.config import load_config
from eval_kit.init import InitError, init_project

from salles import SCENARIOS, run_agent


def run(run_id, request, variant="ok", error=None):
    """Un run de production tel que LangSmith le renvoie (la cible tracée reçoit `inputs`)."""
    return NS(id=run_id, inputs={"inputs": request}, outputs=run_agent(request, variant), error=error)


def historique(scores: list[float]) -> list[tuple[datetime, float]]:
    """(heure, score) d'une suite de runs, du plus ancien au plus récent."""
    t0 = datetime(2026, 12, 4, 8)
    return [(t0 + timedelta(minutes=i), s) for i, s in enumerate(scores)]


def test_ex1_init_ecrit_un_projet_complet_et_valide(ex, tmp_path):
    assert ex.initialiser(tmp_path, "agent") == [
        ".github/CODEOWNERS", ".github/workflows/eval-gate.yml", "data/scenarios.json",
        "eval.toml", "evaluation/__init__.py", "evaluation/evaluators.py"]
    config = load_config(tmp_path / "eval.toml")
    assert config.project.profile == "agent" and config.dataset.name == "salles-scenarios"
    assert "/eval.toml @equipe-eval" in (tmp_path / ".github/CODEOWNERS").read_text()


def test_ex1_init_n_ecrase_jamais_un_fichier(ex, tmp_path):
    (tmp_path / "eval.toml").write_text("le mien")
    with pytest.raises(InitError, match="eval.toml"):
        ex.initialiser(tmp_path, "rag")
    assert (tmp_path / "eval.toml").read_text() == "le mien"
    assert not (tmp_path / "evaluation").exists()


def test_ex2_seuls_les_nouveaux_scenarios_sont_ajoutes(ex):
    deja_la = [dict(reversed(list(s["inputs"].items()))) for s in SCENARIOS[:5]]   # autre ordre
    panne = {"id": "s9", "inputs": {"people": 4, "date": "2026-12-10", "failing_tools": ["check_availability"]}}
    ajouts = ex.exemples_a_ajouter(SCENARIOS + [panne], deja_la)
    assert [e["inputs"] for e in ajouts] == [s["inputs"] for s in SCENARIOS[5:]] + [panne["inputs"]]
    assert all(e["split"] == "holdout" for e in ajouts) and ajouts[-1]["outputs"] == {}


def test_ex2_un_fichier_avec_todo_ne_part_pas(ex, tmp_path):
    init_project(tmp_path, "agent", "demo")
    assert ex.pret_a_envoyer(tmp_path / "data/scenarios.json") is False
    propre = tmp_path / "salles.json"
    propre.write_text(json.dumps(SCENARIOS, ensure_ascii=False))
    assert ex.pret_a_envoyer(propre) is True


def test_ex3_seuls_les_evaluateurs_sans_reference_vont_en_production(ex):
    evaluateurs = [ex.reservation_verifiee, ex.decision_correcte, ex.message_poli, ex.date_donnee]
    assert ex.evaluateurs_production(evaluateurs) == ["reservation_verifiee", "message_poli", "date_donnee"]


def test_ex3_un_run_trace_est_note_quelle_que_soit_la_forme(ex):
    bon = run("r1", {"people": 4, "date": "2026-12-10"})
    assert ex.noter_un_run(ex.message_poli, bon) == 1.0          # dict
    assert ex.noter_un_run(ex.reservation_verifiee, bon) == 1.0  # int
    assert ex.noter_un_run(ex.date_donnee, bon) == 1.0           # bool, inputs déballés
    assert ex.noter_un_run(ex.date_donnee, run("r2", {"people": 3}, "guess_date")) == 0.0
    assert ex.noter_un_run(ex.message_poli, run("r3", {"people": 3}, "rude")) == 0.0


def test_ex4_chaque_run_recoit_un_score_par_evaluateur(ex):
    runs = [run("r1", {"people": 4, "date": "2026-12-10"}), run("r2", {"people": 40, "date": "2026-12-10"}),
            run("r3", {"people": 2, "date": "2026-12-11"}, "rude"),
            run("r4", {"people": 4, "date": "2026-12-10"}, "skip_check"),
            run("r5", {"people": 4, "date": "2026-12-10"}, error="timeout")]
    client = ex.FauxClient()
    resultat = ex.noter_production(runs, client)
    assert (resultat["runs"], resultat["scored"], resultat["errors"]) == (5, 4, [])
    assert ("r3", "message_poli", 0.0) in client.created
    assert ("r4", "reservation_verifiee", 0.0) in client.created
    assert not any(run_id == "r5" for run_id, _, _ in client.created)    # erreur : pas un score (P9)


def test_ex4_un_run_deja_note_n_est_pas_renote(ex):
    client = ex.FauxClient(deja={"r1": ["reservation_verifiee", "message_poli"], "r2": ["message_poli"]})
    runs = [run("r1", {"people": 4, "date": "2026-12-10"}), run("r2", {"people": 3})]
    resultat = ex.noter_production(runs, client)
    assert resultat["scored"] == 1 and client.created == [("r2", "reservation_verifiee", 1.0)]


def test_ex5_un_mauvais_deploiement_declenche_l_alerte(ex):
    avant = [1.0] * 38 + [0.0] * 2                 # 40 runs à 95 %
    apres = [1.0] * 6 + [0.0] * 14                 # 20 derniers runs à 30 %
    a = ex.alerte("reservation_verifiee", historique(avant + apres), window=20, reference=40)
    assert a.fired and a.message.startswith("ALERT reservation_verifiee: 95% -> 30%")
    assert "(-65 points)" in a.message


def test_ex5_petite_baisse_ou_trop_peu_de_runs_pas_d_alerte(ex):
    petit = ex.alerte("message_poli", historique([1.0] * 38 + [0.0] * 2 + [1.0] * 18 + [0.0] * 2),
                      window=20, reference=40)
    assert not petit.fired and "(-5 points)" in petit.message            # tolérance 10
    peu = ex.alerte("message_poli", historique([1.0] * 5 + [0.0] * 20), window=20, reference=40)
    assert not peu.fired and "not enough runs" in peu.message             # 5 runs avant < 10
