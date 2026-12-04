# Module 4 — Écrire des évaluateurs : ce que LangSmith appelle sur chaque exemple

## Pourquoi

Les modules 1 à 3 donnent des contrôles. Pour qu'ils servent dans une expérience LangSmith
(et dans la barrière de CI d'eval-kit), il faut les emballer dans des **évaluateurs** : des
fonctions que `client.evaluate` appelle sur chaque exemple du dataset.

Et il en faut plusieurs, qui regardent des choses différentes, parce qu'un seul angle se fait
tromper :

- **Bonnes réponses, mauvais chemin.** Dans refund-agent, le sabotage s1 remboursait sans
  vérifier l'éligibilité : décisions justes, chemin faux. Seul l'évaluateur de trajectoire,
  avec sa barrière, l'a bloqué (PR #11, code de sortie 1). Même chose dans la démo graphe :
  sauter le manager laissait le statut final juste par chance ; seul le chemin le montrait.
- **Bonne apparence, réponse devinée.** Dans le cas R2 de refund-agent, l'outil est en panne
  pour le client koffi. Répondre `not_eligible` aurait l'air juste, mais c'est une devinette :
  la réponse attendue est `temporary_error`.

Sur l'agent de salles, on retrouve les deux pièges : `skip_check` garde la bonne décision sur
6 scénarios sur 8 avec un chemin interdit ; `guess_date` invente une date sur s6, et son
chemin a l'air parfait.

## Concept 1 : la cible (`target`)

`client.evaluate(target, data=dataset, evaluators=[...])` appelle `target(inputs)` sur chaque
exemple. Ce que la cible renvoie devient `outputs` pour tous les évaluateurs : mets-y **tout**
ce qu'ils auront besoin de lire, en types simples (JSON).

```python
from dataclasses import asdict

def target(inputs: dict) -> dict:
    result = run_agent(inputs)
    steps = from_langchain_messages(result["messages"])
    return {"decision": result["decision"], "room_id": result["room_id"],
            "tools": [s.tool for s in steps],
            "steps": [asdict(s) for s in steps],     # un Step n'est pas du JSON : asdict
            "tokens": result["tokens"], "message": result["message"]}
```

Les `steps` voyagent en dicts ; l'évaluateur les remet en `Step` avec `Step(**s)`.

## Concept 2 : les signatures

LangSmith regarde **les noms des paramètres** et ne passe que ceux demandés :

| Signature | Reçoit | Exemple |
|---|---|---|
| `(outputs)` | ce que la cible a renvoyé | `trajectoire` |
| `(outputs, reference_outputs)` | + la réponse attendue du dataset | `decision_correcte` |
| `(inputs, outputs)` | + la demande de l'utilisateur | `date_respectee` |

Les noms sont imposés : LangSmith ne reconnaît ni `sorties` ni `ref`.

## Concept 3 : ce qu'un évaluateur renvoie

```python
def decision_correcte(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["decision"] == reference_outputs["decision"]   # clé = nom de la fonction

def trajectoire(outputs: dict) -> dict:
    steps = [Step(**s) for s in outputs["steps"]]
    report = evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES, loops=LIMITES_BOUCLES)
    return {"key": "trajectoire", "score": report["score"],
            "comment": " ; ".join(report["errors"]) or "trajectoire valide"}
```

Un `bool` suffit quand tout tient en oui/non. Un dict `{"key", "score", "comment"}` donne un
score nuancé et, surtout, **la raison** : c'est elle que tu liras dans LangSmith quand un score
baisse. Garde `key` égal au nom de la fonction : la barrière d'eval-kit retrouve les
évaluateurs de `eval.toml [rules]` par leur `__name__`.

## Concept 4 : le code d'abord (P3)

Principe P3 d'eval-kit : **tout ce qui est vérifiable par du code l'est par du code** (outil
appelé, argument, montant, format, ordre). Le juge LLM ne sert qu'aux questions de sens (la
politesse de la variante `rude`, plus tard). Les cinq évaluateurs de ce module sont du code :
gratuits, instantanés, toujours le même verdict.

## Concept 5 : avec ou sans référence

| | Avec référence | Sans référence |
|---|---|---|
| Exemples | `decision_correcte`, `salle_correcte`, `outils_corrects` | `trajectoire`, `date_respectee` |
| Où | CI, sur le dataset | CI **et** production |

En production, un vrai client n'a pas de réponse attendue : seuls les évaluateurs sans
`reference_outputs` peuvent y tourner. Ce sont **les mêmes fonctions** qu'en CI.

```python
from eval_kit.online import reference_free
reference_free(trajectoire)        # True : pas de paramètre reference_outputs
reference_free(decision_correcte)  # False
```

`date_respectee` montre l'intérêt de `inputs` : sans référence, elle voit quand même que
l'utilisateur n'a pas donné de date et que l'agent a réservé.

## Ce que voit chaque évaluateur

| Variante | decision | trajectoire | date_respectee |
|---|---|---|---|
| `skip_check` | juste sur 6/8 | 0 sur s1, s2, s3, s7 (et s4, s8) | rien |
| `guess_date` | fausse sur s6 | 1,0 partout | fausse sur s6 |

Aucun angle seul ne suffit. `verbose` et `rude` ne sont vus par aucun des cinq : ce sera le
travail des modules sur le coût et sur le juge.

## Pièges

- **Ne mesurer que la réponse finale** : `skip_check` aurait l'air presque parfait.
- **Ne mesurer que le chemin** : `guess_date` a un chemin parfait, avec une date inventée.
- **Renommer un paramètre** (`ref` au lieu de `reference_outputs`) : LangSmith ne reconnaît
  pas ce nom, l'évaluateur ne reçoit pas la référence.
- **Renvoyer des `Step`** dans `outputs` : ce ne sont pas des dicts JSON, passe par `asdict`.
- **Une `key` différente du nom de la fonction** : la règle de `eval.toml` ne retrouve plus
  son score.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/04_evaluateurs -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
