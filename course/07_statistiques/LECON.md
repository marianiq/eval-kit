# Module 7 — Les statistiques : une baisse est-elle réelle ?

## Pourquoi

Le candidat fait 7 points de moins que la baseline. Faut-il bloquer ? Pas forcément : sur
quelques scénarios, 7 points peuvent venir du hasard. Il faut savoir si la baisse est
**prouvée**.

Dans refund-agent, deux sabotages l'ont montré :

- **sabotage s4** (l'agent invente l'éligibilité quand un outil est en panne) : −7,1 points,
  IC 95 % [−21,4 ; +0,0]. L'intervalle touche 0 : la baisse **n'est pas prouvée**. C'est la
  règle de **sécurité** (P2, tolérance zéro, vérifiée par du code) qui l'a bloqué quand même ;
- **sabotage s5** : −26,2 points, IC [−50,0 ; −7,1]. L'intervalle est entièrement sous 0 :
  baisse **prouvée**, bloquée.

Avec 14 scénarios, une baisse n'est prouvable qu'à partir de 4 scénarios cassés, soit 29
points. Pour prouver une baisse de 10 points, il en faudrait 36. La statistique dit ce qu'on
peut affirmer ; la puissance dit ce qu'on **ne peut pas** voir.

## L'unité, c'est le scénario

Les répétitions d'un même scénario ne sont pas indépendantes : un scénario difficile échoue
souvent à chaque fois. Si on rééchantillonne les **exécutions**, on fait comme si on avait
3 fois plus de cas qu'en réalité, et l'intervalle paraît plus étroit qu'il n'est.

Donc : on fait la moyenne des répétitions de chaque scénario, puis on rééchantillonne les
**scénarios entiers** (design, section 4).

## `bootstrap_mean_ci` : un score et son intervalle

```python
from eval_kit.stats import bootstrap_mean_ci

par_scenario = [sum(n) / len(n) for n in notes.values()]     # une valeur par scénario
moyenne, low, high = bootstrap_mean_ci(par_scenario)        # fractions, seed=0 par défaut
```

Le bootstrap tire 10 000 fois, avec remise, autant de scénarios qu'il y en a, et calcule la
moyenne de chaque tirage. L'IC 95 % garde les 95 % du milieu. Avec `seed=0`, mêmes notes =
même intervalle : les tests sont déterministes.

## `bootstrap_diff_ci` : comparer deux versions, appariées

```python
from eval_kit.stats import bootstrap_diff_ci

baseline = {"s1": [1, 1, 1], "s2": [1, 1, 1], ...}     # {scénario: [notes des répétitions]}
candidat = {"s1": [1, 1, 1], "s2": [0, 0, 0], ...}
diff, low, high = bootstrap_diff_ci(baseline, candidat)   # candidat − baseline, en fractions
```

**Apparié** : chaque tirage prend les **mêmes** scénarios pour les deux versions, on compare
donc toujours sur des cas identiques. `diff > 0` : le candidat est meilleur.

## La décision de non-infériorité

On bloque si la **borne haute** de l'IC est sous `−marge` (la marge est en points dans
`eval.toml`, la différence en fractions) :

```python
bloque = high < -marge / 100
```

Autrement dit : on bloque quand on est sûr que la baisse dépasse ce qu'on tolère. Une baisse
non prouvée est affichée dans le rapport, mais ne bloque pas. C'est pour ça que tout ce qui
est dangereux doit être une règle de sécurité vérifiée par du code, pas une métrique de qualité.

## `consistency` : pass^k

```python
from eval_kit.stats import consistency

consistency({"s1": [1, 1, 1], "s3": [1, 0, 1], "s6": [0, 0, 0]})
# {"always": ["s1"], "flaky": ["s3"], "never": ["s6"], "pass_hat_k": 0.333...}
```

Une exécution réussit seulement avec une note de 1. **pass^k** = part des scénarios réussis à
**toutes** les répétitions : un vrai client n'a qu'une chance, pas k. Un scénario **instable**
(flaky) cache souvent un juge bruité : dans refund-agent, le même message sur des câbles USB-C
a été jugé 1 fois sur 3 conforme et 2 fois non conforme.

## La puissance : `detectable_drop` et `scenarios_needed`

Modèle : une régression casse des scénarios entiers. Un tirage bootstrap ne voit **aucune**
baisse s'il ne tire aucun des `m` scénarios cassés parmi `n`, avec la probabilité
`(1 − m/n)^n`. La baisse est prouvée quand cette probabilité est sous 2,5 %.

```python
from eval_kit.stats import detectable_drop, scenarios_needed

detectable_drop(14)       # 4 : il faut casser 4 scénarios sur 14 (29 points)
detectable_drop(8)        # 3 : 3 sur 8, soit 37,5 points
scenarios_needed(0.10)    # 36 : pour prouver 10 points (0.10 = 10 points, une fraction)
```

Avec les 8 scénarios de l'agent de salles, une version qui **réserve sans vérifier** casse
2 scénarios (−25 points) : `(6/8)^8 ≈ 10 %` des tirages ne voient aucune baisse, l'IC monte
jusqu'à 0, la barrière ne peut pas bloquer. Une petite baisse est invisible, quoi qu'on fasse.

## Pièges

- Rééchantillonner les exécutions au lieu des scénarios : intervalle trop étroit, faux blocages.
- Confondre points et fractions : `marge` est en points, `high` en fraction (`-marge / 100`).
- Lire « pas prouvé » comme « pas de baisse » : c'est seulement « pas assez de scénarios pour
  le dire ».
- Compter sur la qualité pour attraper un comportement dangereux : sur un petit dataset,
  seule une règle de sécurité le bloque à coup sûr.
- Ajouter des répétitions pour gagner en puissance : elles réduisent le bruit du juge, mais
  ne remplacent pas des scénarios nouveaux.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/07_statistiques -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
