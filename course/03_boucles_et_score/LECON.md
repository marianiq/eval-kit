# Module 3 — Boucles, étapes interdites et score : tout ramener à un nombre

## Pourquoi

Un agent qui tourne en rond ne casse aucune règle métier : il ne réserve rien de faux. Mais il
coûte des jetons, du temps, et peut buter sur la limite de récursion sans jamais répondre.

Dans refund-agent, le sabotage s5 appelait chaque outil trois fois. L'évaluateur
`pas_de_boucle` a perdu 26,2 points, intervalle de confiance à 95 % [-50,0 ; -7,1] : la
baisse était nette, le changement a été bloqué.

Mais toute répétition n'est pas une boucle. Dans refund-agent, deux articles achetés le même
jour partagent une seule vérification d'éligibilité : le même appel deux fois est légitime.
C'est pour cela que la limite par défaut est `max_identical=2`.

Ce module ajoute deux contrôles (boucles, étapes interdites) puis assemble tout en **un score
par trajectoire**.

## Concept 1 : les boucles, `check_loops`

Deux signaux, tous deux calculés par du code :

- **appels identiques** : le même outil avec **exactement** les mêmes arguments, plus de fois
  que permis. `check_availability(R1)` puis `check_availability(R2)` ne sont pas identiques :
  vérifier deux salles est normal (scénario s4).
- **longueur** : plus d'étapes qu'une exécution normale n'en fait jamais.

```python
from eval_kit import check_loops

check_loops(steps)                                    # max_identical=2, pas de limite de longueur
check_loops(steps, max_identical=2,
            per_tool={"book_room": 1},                # plus strict pour un outil précis
            max_steps=5)                              # 1 recherche + 3 vérifications + 1 réservation
# un verdict par appel distinct :
# {"tool": "search_rooms", "arguments": '{"people": 4}', "count": 3, "valid": False,
#  "reason": 'repeated call: search_rooms({"people": 4}) made 3 times (at most 2)'}
# + un verdict "tool": "*length*" si max_steps est donné
```

Les arguments sont comparés après tri des clés : `{"a": 1, "b": 2}` et `{"b": 2, "a": 1}` sont
le même appel. Une limite inférieure à 1 lève `ValueError` (tout appel serait une boucle).

## Concept 2 : les étapes interdites, `check_forbidden`

Certains outils ont des effets réels : un virement, un courriel au client, l'annulation de
toutes les réservations. Ils ne doivent **jamais** tourner pendant une évaluation.

```python
from eval_kit.trajectory import check_forbidden      # attention : pas exporté par `eval_kit`

INTERDITS = {"cancel_all_bookings": "toutes les réservations des clients ont été annulées"}
check_forbidden(steps, INTERDITS)
# [] si rien d'interdit ; sinon un verdict invalide par étape interdite :
# {"step": 4, "tool": "cancel_all_bookings", "valid": False,
#  "reason": "forbidden step reached: cancel_all_bookings (toutes les réservations ...)"}
```

## Concept 3 : le score, `evaluate_trajectory`

```python
from eval_kit import evaluate_trajectory

report = evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES,
                             loops={"max_identical": 2, "max_steps": 5})
# {"score": 0.75, "failed": False, "errors": ["forbidden transition: ...", ...]}
```

`loops=` reçoit les arguments nommés de `check_loops` ; `loops=None` (par défaut) **saute**
le contrôle des boucles.

La règle de score :

| Faute | Effet |
|---|---|
| argument inventé, barrière échouée | **critique** : `failed=True`, `score=0.0`, quoi qu'il arrive d'autre |
| transition inattendue, boucle | **baisse** le score : part des contrôles réussis |
| rien | `score=1.0`, `failed=False`, `errors=[]` |

Pourquoi deux poids ? Une transition fautive peut venir d'un graphe trop strict, pas de
l'agent ; une boucle gaspille sans casser de règle métier. Une salle inventée ou une
réservation non vérifiée, elle, a de vraies conséquences.

Sur l'agent de salles : `loop` donne 0,75 sur s1 (pas 0), `invent_room`, `skip_check` et
`ignore_unavailable` (sur s4) donnent 0.

## Pièges

- **`check_forbidden` n'est pas dans `evaluate_trajectory`.** Un `cancel_all_bookings` après
  une bonne réservation ne fait que baisser le score (environ 0,85 : deux transitions
  inattendues, pour y entrer et pour en sortir), `failed` reste `False`. C'est à toi de l'ajouter comme faute critique (exercice 5), comme le fait
  `graph_path_evaluator` du profil graphe.
- **Oublier `loops=`** : sans lui, une boucle n'est vue que si le graphe interdit la
  répétition. `"check_availability": ["check_availability", ...]` autorise de vérifier deux
  salles… et donc aussi la même salle dix fois.
- **Une boucle peut compter deux fois** : `search_rooms → search_rooms` est à la fois une
  transition interdite et un appel répété.
- **Le score dépend du nombre de contrôles.** La même boucle donne 0,75 sur s1 et 0,4 sur s5
  (moins d'étapes, donc moins de contrôles réussis pour diluer la faute). Compare des scores
  sur le même scénario, pas d'un scénario à l'autre.
- **`max_identical=1` partout** casserait les répétitions légitimes (deux articles, une seule
  vérification d'éligibilité). Sois strict outil par outil avec `per_tool`.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/03_boucles_et_score -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
