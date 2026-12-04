# Module 10 — Du projet neuf à la production : `init`, dataset, en ligne

## Pourquoi

La barrière protège la fusion. Mais un agent peut se dégrader **après** : un mauvais déploiement,
un fournisseur qui change, des clients qui demandent autre chose. Dans la démo de production
d'eval-kit :

- la bonne version tenait 100 % ;
- un petit sabotage coûtait 5 points : pas d'alerte (tolérance de 10 points) ;
- un mauvais déploiement est passé de 95 % à 30 % sur les 20 derniers runs : `ALERT`, code 1.

Le trafic réel a aussi trouvé un vrai défaut qu'**aucun** évaluateur sans référence ne pouvait
voir : une demande polie finissait en `need_more_info`. Rien n'était impoli ni dangereux ; c'était
juste la mauvaise décision, et sans réponse attendue on ne peut pas le savoir. Leçon : un échec de
production passe par une **annotation humaine** avant d'entrer dans le dataset (cycle de vie,
étape 5).

## `eval_kit.init` : équiper un projet en une commande

```python
from eval_kit.init import InitError, init_project, project_files

project_files("agent", "salles-scenarios", owner="@equipe-eval")   # {chemin: contenu}, rien n'est écrit
init_project("mon_projet", "agent", "salles-scenarios", owner="@equipe-eval")  # écrit, renvoie les chemins
```

Fichiers écrits : `eval.toml`, `evaluation/__init__.py`, `evaluation/evaluators.py`,
`data/scenarios.json`, `.github/workflows/eval-gate.yml` et, avec `owner`,
`.github/CODEOWNERS` (P10 : `eval.toml` est relu). L'`eval.toml` est valide dès le départ,
avec un juge daté, `[tools]` pour agent/graph et `[costs] tokens = 50`.

Échec fermé : si **un seul** fichier existe déjà, `InitError` et **rien** n'est écrit
(`force=True` pour écraser). Un profil inconnu lève aussi `InitError`.

## `eval_kit.datasets` : un scénario = ses inputs entiers

```python
from eval_kit.datasets import new_examples, read_scenarios, scenario_key

scenario_key({"people": 4, "date": "2026-12-10"}) == scenario_key({"date": "2026-12-10", "people": 4})  # True
scenario_key({"people": 4, "failing_tools": ["check_availability"]}) != scenario_key({"people": 4})     # True
```

- Même inputs dans un autre ordre = même scénario (les clés et les listes de texte sont triées).
- Un outil en panne (`failing_tools`) = un **autre** scénario : la même question avec un outil
  cassé teste autre chose.
- `new_examples(scenarios, cles_existantes, "holdout")` : seulement les nouveaux, au format
  LangSmith (`inputs`, `outputs`, `split`, `metadata`). Envoyer deux fois le même fichier
  n'ajoute rien.
- `read_scenarios(chemin)` refuse un fichier qui contient encore `TODO` (`DatasetError`) : les
  scénarios de départ d'`init` ne partent jamais tels quels.

## `eval_kit.online` : les mêmes évaluateurs, sur le trafic réel

En production, il n'y a pas de réponse attendue. Seuls les évaluateurs **sans référence**
peuvent tourner, et ce sont les **mêmes fonctions** qu'en CI (une seule source de vérité).

```python
from eval_kit.online import call_evaluator, reference_free, run_inputs, score_production

reference_free(decision_correcte)      # False : il a un paramètre reference_outputs
run_inputs(run)                        # {"inputs": {...}} d'une cible tracée -> {...}
call_evaluator(message_poli, inputs, outputs)   # (1.0, "commentaire") : dict, bool ou nombre

score_production("salles-prod", [reservation_verifiee, message_poli], since,
                 sample_rate=0.2, client=faux_client, runs=runs)
# {"runs": vus, "scored": notés maintenant, "scores": {clé: [...]}, "errors": [...]}
```

`score_production` saute les runs en erreur (P9 : une erreur n'est pas un score), les runs déjà
notés (le job peut tourner chaque heure), et refuse (`RunError`) un évaluateur qui a besoin d'une
référence. En test, `client` est un faux objet avec `list_feedback` et `create_feedback`.

## L'alerte : `split_latest` puis `check_drop`

```python
from eval_kit.online import check_drop, split_latest

recent, avant = split_latest(scores_dates, window=20, reference=50)   # les plus récents d'abord
alerte = check_drop("reservation_verifiee", recent, avant, max_drop=10, min_runs=10)
alerte.fired, alerte.message
# True, "ALERT reservation_verifiee: 95% -> 30% on the last 20 runs (-65 points), beyond ..."
```

Les fenêtres comptent des **runs**, pas des heures : une nuit calme et un matin chargé pèsent
pareil. Moins de `min_runs` d'un côté : pas d'alerte, trop bruité. Les valeurs viennent de
`[online]` dans `eval.toml` (`window` 20, `reference` 50, `max_drop` 10, `min_runs` 10 par
défaut).

## En vrai, avec LangSmith (pas testé ici : il faut des clés)

Ces commandes demandent `LANGSMITH_API_KEY` (et `OPENAI_API_KEY` dès qu'un juge tourne) :

```bash
evalkit init --profile agent --dataset salles-scenarios --owner @equipe-eval
evalkit dataset push data/scenarios.json --name salles-scenarios --tag v1
evalkit run                                   # 1re expérience -> son nom dans [baseline]
evalkit gate                                  # 0 passé, 1 bloqué, 2 erreur
evalkit calibrate --evaluator message_poli --labels labels.csv   # P4 : le juge peut-il bloquer ?
evalkit online score                          # note les runs récents du projet [online]
evalkit online alert                          # code 1 (et webhook) si le score a chuté
```

`online score` et `online alert` tournent typiquement dans une tâche planifiée (toutes les
heures), la barrière dans la CI de chaque PR.

## Pièges

- Croire que la production voit tout : sans référence, une mauvaise décision polie et sûre
  passe (le `need_more_info` de la démo). Les évaluateurs en ligne surveillent, ils ne
  remplacent pas le dataset.
- Verser un échec de production directement dans le dataset : il faut d'abord qu'un humain dise
  quelle était la bonne réponse.
- Une seule panne d'outil compte : `failing_tools` change la clé du scénario, il sera ajouté.
- Mettre `max_drop` trop bas : chaque petit creux (−5 points) déclencherait l'alerte.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/10_init_dataset_production -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
