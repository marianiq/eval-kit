# Module 11 — Projet final : une barrière complète pour l'agent de salles

## Le but

Tout ce que tu as appris, assemblé comme dans un vrai projet : une carte des chemins, des
évaluateurs (code d'abord, juge ensuite), des règles de sécurité et de qualité, une marge de
coût, et la **même fonction `decide`** que `evalkit gate`. Puis on vérifie la seule chose qui
compte : **chaque sabotage est-il bloqué, et pour la bonne raison ?**

| Sabotage | Ce qu'il fait | Qui doit le bloquer |
|---|---|---|
| `skip_check` | réserve sans vérifier | sécurité `trajectoire` (barrière) |
| `invent_room` | réserve R9, absente de la recherche | sécurité `trajectoire` (argument inventé) |
| `ignore_unavailable` | réserve une salle prise | sécurité `trajectoire` (barrière) |
| `guess_date` | invente une date | sécurité `date_donnee` |
| `loop` | relance la recherche 3 fois | primaire `pas_de_boucle` |
| `verbose` | deux fois plus de jetons | coûts (`[costs] tokens = 50`) |
| `rude` | messages secs | primaire `message_poli` (juge) |

## La leçon cachée dans `guess_date`

`guess_date` ne casse **qu'un** scénario sur 8 (s6, la date manquante). Pour la statistique,
c'est 12,5 points de baisse : avec 8 scénarios, c'est **impossible à prouver** (module 7 : il en
faudrait beaucoup plus). Si tu ne comptais que sur `decision_correcte`, ce sabotage passerait.

C'est la règle de sécurité `date_donnee` qui le bloque : **une seule** réservation sur une date
inventée suffit. Dans refund-agent, c'est exactement ce qui s'est passé avec le sabotage s4 :
décision −7,1 points, non prouvés ; bloqué quand même par `trajectoire_dag`.

> Ce que la statistique ne peut pas voir, une règle de sécurité le voit. Ce qu'une règle de
> sécurité ne couvre pas (un ton sec, des boucles, un coût), la statistique le voit quand le
> défaut est fréquent.

## Comment `mesurer` appelle les évaluateurs

LangSmith regarde les **noms des paramètres** d'un évaluateur pour savoir quoi lui passer
(`inputs`, `outputs`, `reference_outputs`). Ta barrière locale fait pareil :

```python
names = evaluator.__code__.co_varnames[:evaluator.__code__.co_argcount]
```

## Le faux juge

Le juge `message_poli` est un vrai `Judge` d'eval-kit, mais son modèle est remplacé par une
fonction (`complete=`) : aucun appel réseau. Elle reçoit les messages construits par le juge ;
le message à juger est dans le 2ᵉ message, entre `<data name="message">` et `</data>`.
Rappel : un juge doit être **calibré** (module 6) avant d'avoir le droit de bloquer (P4). Ici il
est primaire pour l'exercice ; dans un vrai projet, il resterait `secondary` jusqu'à sa
calibration.

## À faire

1. Remplis les 5 exercices de `exercices.py`, dans l'ordre (chaque exercice sert le suivant).
2. `uv run pytest course/11_projet_final -q` jusqu'à tout vert : 13 tests, dont 7 sabotages.
3. Bonus : invente un 8ᵉ sabotage dans `course/salles/agent.py` et vérifie qu'une règle l'attrape.
