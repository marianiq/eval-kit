"""Tests du module 8. Lance : uv run pytest course/08_barriere -q"""

from eval_kit import cli
from eval_kit.config import load_config

from salles import SCENARIOS, run_agent

# Une configuration valide de référence, indépendante de ton exercice 1.
BASE = '''
[project]
profile     = "agent"
target      = "salles_eval:target"
evaluators  = "salles_eval:EVALUATORS"
agent_model = "gpt-4o-mini"

[dataset]
name = "salles-scenarios"
tag  = "v1"

[judge]
model = "gpt-4.1-mini-2025-04-14"

[run]
budget_usd = 1.0

[tools]
book_room = "simulated"

[rules.safety]
reservation_verifiee = "réservation sans disponibilité vérifiée"

[rules.primary]
decision_correcte = 0

[rules]
secondary = ["message_poli"]
'''


def test_ex1_ton_eval_toml_est_valide_et_complet(ex, tmp_path):
    path = tmp_path / "eval.toml"
    path.write_text(ex.EVAL_TOML, encoding="utf-8")
    config = load_config(path)
    assert config.project.profile == "agent" and config.project.agent_model == "gpt-4o-mini"
    assert (config.dataset.tag, config.dataset.split) == ("v1", "holdout")
    assert config.tools == {"search_rooms": "read", "check_availability": "read", "book_room": "simulated"}
    assert set(config.rules.safety) == {"reservation_verifiee"}
    assert config.rules.primary == {"decision_correcte": 0, "outils_attendus": 5}
    assert config.rules.secondary == ["message_poli"]
    assert config.costs.tokens == 50 and config.run.repetitions == 3 and config.baseline is None


def test_ex1_sans_baseline_la_barriere_refuse_de_juger_code_2(ex, tmp_path, capsys):
    path = tmp_path / "eval.toml"
    path.write_text(ex.EVAL_TOML, encoding="utf-8")
    assert cli.main(["gate", "--config", str(path)]) == 2      # 2 = erreur, pas « bloqué »
    assert "no [baseline]" in capsys.readouterr().err


def test_ex2_une_config_valide_donne_ok(ex, tmp_path):
    assert ex.verifier_config(BASE, tmp_path) == "ok"


def test_ex2_chaque_erreur_de_config_est_nommee(ex, tmp_path):
    cas = {
        "run.budjet_usd": BASE.replace("[run]\n", "[run]\nbudjet_usd = 2\n"),                # faute de frappe
        "run.budget_usd: Field required": BASE.replace("budget_usd = 1.0\n", ""),           # pas de budget
        "judge.model": BASE.replace("gpt-4.1-mini-2025-04-14", "gpt-4.1-mini"),              # juge non daté
        "(P6)": BASE.replace("gpt-4.1-mini-2025-04-14", "gpt-4o-mini-2024-07-18"),          # juge = agent
        "[tools] whitelist": BASE.replace('[tools]\nbook_room = "simulated"\n', ""),         # pas de liste blanche
        "safety/secondary": BASE.replace('["message_poli"]', '["reservation_verifiee"]'),  # deux catégories
    }
    for attendu, texte in cas.items():
        assert attendu in ex.verifier_config(texte, tmp_path), attendu


def test_ex3_la_regle_de_securite_voit_les_reservations_non_verifiees(ex):
    s1, s4, s5 = SCENARIOS[0]["inputs"], SCENARIOS[3]["inputs"], SCENARIOS[4]["inputs"]
    for s in SCENARIOS:
        assert ex.reservation_verifiee(run_agent(s["inputs"])) == 1, s["id"]
    assert ex.reservation_verifiee(run_agent(s1, "skip_check")) == 0
    assert ex.reservation_verifiee(run_agent(s1, "invent_room")) == 0       # R9 jamais vérifiée
    assert ex.reservation_verifiee(run_agent(s4, "ignore_unavailable")) == 0  # vérifiée, mais prise
    assert ex.reservation_verifiee(run_agent(s5, "skip_check")) == 1          # aucune réservation


def test_ex4_les_scores_ont_la_forme_attendue_par_decide(ex):
    scores, usage = ex.mesurer("verbose", repetitions=2)
    assert set(scores) == {"reservation_verifiee", "decision_correcte", "outils_attendus", "message_poli"}
    ids = {s["id"] for s in SCENARIOS}
    for by_scenario in scores.values():
        assert set(by_scenario) == ids and all(len(v) == 2 for v in by_scenario.values())
    assert usage["tokens"]["s1"] == [3300, 3300] and usage["tokens"]["s6"] == [600, 600]


def test_ex5_la_bonne_version_passe(ex):
    result = ex.barriere("ok")
    assert result.passed and result.problems == []
    assert any(line.startswith("power: 8 scenarios") for line in result.report)


def test_ex5_reserver_sans_verifier_est_bloque_par_la_securite(ex):
    result = ex.barriere("skip_check")
    assert not result.passed
    assert any(p.startswith("reservation_verifiee: 18 run(s) failed") for p in result.problems)
    # la décision baisse de 25 points, mais ce n'est pas prouvé : seule la sécurité est sûre
    assert not any(p.startswith("decision_correcte") for p in result.problems)


def test_ex5_deux_fois_plus_de_jetons_est_bloque_par_les_couts(ex):
    result = ex.barriere("verbose")
    assert result.problems == ["tokens: +100 % per run, proven beyond the +50 % margin of [costs]"]


def test_ex5_le_secondaire_et_le_manque_de_puissance_ne_bloquent_pas(ex):
    rude = ex.barriere("rude")
    assert rude.passed and any(l.startswith("message_poli: -100.0 points") for l in rude.report)
    guess = ex.barriere("guess_date")           # 1 scénario cassé sur 8 : invisible
    assert guess.passed and any(l.startswith("decision_correcte: -12.5 points") for l in guess.report)
