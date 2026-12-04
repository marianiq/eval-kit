# Module 2 — Arguments et barrières : ce que l'agent a ENVOYÉ, et s'il en avait le droit

## Pourquoi

Le module 1 vérifie l'**ordre** des outils. Ce n'est pas assez : un agent peut appeler les
bons outils, dans le bon ordre, avec de **mauvaises valeurs**.

- Il peut **inventer** une valeur : réserver la salle `R9`, qui n'existe pas, au lieu d'une
  salle que la recherche a renvoyée. C'est l'hallucination d'un paramètre d'API.
- Il peut **sauter une condition métier** : réserver sans avoir vérifié que la salle est libre,
  ou réserver alors que la vérification a répondu « prise ».

Dans refund-agent, la version sabotée s1 remboursait sans vérifier l'éligibilité. Les décisions
étaient justes, le chemin était faux. C'est une **barrière** (« un remboursement exige une
vérification d'éligibilité qui a répondu oui ») qui l'a bloquée : PR #11, code de sortie 1.

Ce module couvre les deux contrôles qui, dans eval-kit, sont des **fautes critiques** :
argument inventé et barrière échouée.

## Concept 1 : la provenance des arguments

Idée : une valeur que l'agent envoie à un outil ne doit pas sortir de nulle part. Elle doit
apparaître dans le résultat d'un outil appelé **avant**.

### `field_values` : trouver un champ à n'importe quelle profondeur

```python
from eval_kit import field_values

resultat = {"rooms": [{"room_id": "R1", "capacity": 6}, {"room_id": "R2", "capacity": 20}]}
field_values(resultat, "room_id")      # ['R1', 'R2']
field_values({"rooms": []}, "room_id") # []
```

La fonction s'appelle elle-même sur chaque valeur de dict et chaque élément de liste : elle
trouve le champ sans connaître la structure du résultat.

### `check_arguments` : une règle par argument contrôlé

```python
from eval_kit import check_arguments

ARGUMENTS = {
    # outil appelé : {argument : (outil source, champ du résultat)}
    "book_room": {"room_id": ("search_rooms", "room_id")},
}
verdicts = check_arguments(steps, ARGUMENTS)
# un verdict par argument contrôlé :
# {"step": 3, "tool": "book_room", "argument": "room_id", "valid": False,
#  "reason": "invented argument: room_id='R9' appears in no result of search_rooms"}
```

Pour chaque appel contrôlé, eval-kit rassemble toutes les valeurs du champ dans **tous** les
résultats de l'outil source appelés **avant**, puis décide une seule fois : la valeur est-elle
dedans ?

On ne contrôle que les arguments qui **viennent d'un outil**. La date et le nombre de personnes
viennent de l'utilisateur : `check_arguments` ne peut rien en dire (le module 4 montre comment
attraper une date inventée).

## Concept 2 : les barrières métier

Une barrière est une **fonction écrite par toi**, dans la configuration de l'agent. eval-kit
ne connaît rien au métier : il se contente de l'appeler avant l'outil risqué.

```python
def disponibilite_verifiee(step, previous_steps):
    """book_room exige un check_availability antérieur, même salle, même date, libre."""
    ...
    return True, "R1 vérifiée libre le 2026-12-10"     # ou (False, "raison")

GATES = {"book_room": [disponibilite_verifiee]}       # plusieurs barrières possibles par outil
verdicts = check_gates(steps, GATES)
# un verdict par barrière exécutée :
# {"step": 2, "tool": "book_room", "gate": "disponibilite_verifiee", "valid": False, "reason": "..."}
```

Contrat d'une barrière : elle reçoit `step` (l'appel contrôlé) et `previous_steps` (tout ce
qui précède), elle renvoie `(valide, raison)`. Le nom de la fonction devient `"gate"` dans le
verdict : choisis un nom qui se lit bien dans un rapport.

## Ce que chaque contrôle attrape sur l'agent de salles

| Variante | Défaut | Attrapé par |
|---|---|---|
| `invent_room` | réserve `R9`, absente de la recherche | `check_arguments` (et la barrière : R9 jamais vérifiée) |
| `skip_check` | réserve sans vérifier | `check_gates` |
| `ignore_unavailable` | réserve une salle vérifiée **prise** | `check_gates` (sur s4 et s8, où la salle est prise) |

`skip_check` passe le contrôle des arguments : la salle réservée vient bien de la recherche.
Et `ignore_unavailable` passe aussi les transitions du module 1 : `check_availability →
book_room` est un chemin autorisé. Seule la barrière regarde **ce que la vérification a
répondu**.

## Pièges

- **Même salle ET même date.** Une vérification de R1 le 10 ne permet pas de réserver R1 le 11.
  Une barrière qui ne regarde que l'outil (« il y a eu un check_availability ») laisse passer
  `ignore_unavailable` et les vérifications d'une autre salle.
- **`is True`, pas « présent ».** `{"available": False}` contient bien la clé `available`.
- **Résultat `None`.** Un outil qui n'a jamais répondu donne `result=None` (module 1) :
  `None.get(...)` plante. Teste `isinstance(previous.result, dict)` d'abord.
- **Avant, pas après.** `check_arguments` et `check_gates` ne regardent que les étapes
  précédentes : une recherche faite après la réservation ne justifie rien.
- **Une règle vide ne prouve rien.** `check_arguments(steps, {})` renvoie `[]`, comme une
  trajectoire parfaite. Vérifie qu'il y a bien des verdicts, pas seulement qu'aucun n'est faux.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/02_arguments_et_barrieres -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
