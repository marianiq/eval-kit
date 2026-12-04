# Module 8 — La barrière : `eval.toml` et `evalkit gate`

## Pourquoi

Une évaluation qui ne bloque rien ne protège rien. La barrière transforme les scores en un
verdict de fusion : la PR passe, ou elle est bloquée.

Dans refund-agent, la version sabotée s4 ne perdait que 7,1 points de décision, une baisse
**non prouvée**. Pourtant la barrière l'a bloquée (code de sortie 1) : la règle de sécurité
`trajectoire_dag` avait 3 exécutions en échec, et en sécurité une seule suffit. Le sabotage s5,
lui, a été bloqué par la statistique : `pas_de_boucle` à −26,2 points, IC 95 % [−50,0 ; −7,1].

Deux fois, la barrière s'est arrêtée en code 2 « incomplete » alors que tous les scores étaient
enregistrés : les statistiques agrégées de LangSmith étaient en retard. S'arrêter était la bonne
réaction (P1, échec fermé) ; eval-kit lit maintenant le feedback de chaque exécution.

## `eval.toml` : la règle du jeu, écrite une fois

```toml
[project]
profile     = "agent"                       # agent | graph | rag | chat
target      = "salles_eval:target"          # "module:fonction"
evaluators  = "salles_eval:EVALUATORS"      # "module:LISTE"
agent_model = "gpt-4o-mini"

[dataset]
name = "salles-scenarios"
tag  = "v1"                                 # version figée (P7) ; split = "holdout" par défaut (P8)

[judge]
model = "gpt-4.1-mini-2025-04-14"           # daté (P5), différent de l'agent (P6)

[run]
repetitions = 3
budget_usd  = 1.0                           # obligatoire : jamais de lancement sans plafond

[tools]                                     # liste blanche : read | simulated | forbidden
book_room = "simulated"

[rules.safety]                              # tolérance zéro
reservation_verifiee = "réservation sans disponibilité vérifiée"

[rules.primary]                             # non-infériorité, marge en points
decision_correcte = 0

[rules]
secondary = ["message_poli"]                # affiché, ne bloque jamais

[costs]
tokens = 50                                 # +50 % de jetons par exécution au maximum
```

## `load_config` : tout est vérifié avant le premier appel payant

```python
from eval_kit.config import ConfigError, load_config

try:
    config = load_config("eval.toml")       # objet en lecture seule
except ConfigError as e:
    print(e)                                # nomme le fichier et chaque champ fautif
```

`ConfigError` est la seule erreur à attraper. Elle arrive quand :

| Erreur | Message (extrait) |
|---|---|
| clé inconnue (`budjet_usd`) | `run.budjet_usd: Extra inputs are not permitted` |
| budget absent | `run.budget_usd: Field required` |
| juge non daté (`gpt-4.1-mini`) | `judge.model: String should match pattern ...` |
| juge = modèle de l'agent | `... a model must not judge itself (P6)` |
| profil agent ou graph sans `[tools]` | `... requires a [tools] whitelist` |
| un évaluateur dans deux catégories | `rules: ... safety/secondary: ['...']` |

Le juge et l'agent sont comparés sans leur date : `gpt-4o-mini` et `gpt-4o-mini-2024-07-18`
sont le même modèle.

## `decide` : trois règles, trois traitements (P2)

Les scores ont la forme `Scores = {évaluateur: {scénario: [un score par exécution]}}`.

```python
from eval_kit.config import CostsConfig, RulesConfig
from eval_kit.gate import decide

result = decide(rules, baseline_scores, candidate_scores, repetitions=3,
                costs=CostsConfig(tokens=50),
                baseline_usage={"tokens": {...}}, candidate_usage={"tokens": {...}})
result.passed     # False dès qu'un problème existe
result.problems   # ce qui bloque
result.report     # tout ce qui a été mesuré
```

- **Sécurité** : un seul 0 bloque, quelle que soit la baseline. Un score **manquant** bloque
  aussi (évaluateur absent, scénario non noté, nombre d'exécutions différent de `repetitions`) :
  c'est P1. Un score partiel (0,5) est une baisse de qualité, pas une violation.
- **Primaire** : bootstrap apparié, qui tire des scénarios entiers. Bloque quand la **borne haute**
  de l'IC 95 % de (candidat − baseline) est sous **−marge**. Sinon : une ligne de rapport.
- **Secondaire** : même comparaison, rapportée seulement. Un juge non calibré reste ici (P4).
- **pass^k** : une ligne par règle, les scénarios instables (`flaky`) ou jamais réussis (`never`).
- **Puissance** : la dernière ligne dit quelle baisse ce dataset peut prouver. Pour refund-agent
  (14 scénarios) : « a drop is proven only from 4 broken scenarios (29 points); 36 scenarios
  would prove a 10-point drop ».

## Les coûts : `check_costs` et `[costs]`

Jetons, dollars et secondes par exécution sont comparés en **ratio** (candidat / baseline,
bootstrap apparié). Sans marge dans `[costs]`, c'est seulement rapporté. Avec `tokens = 50`, ça
bloque quand la **borne basse** de l'IC du ratio dépasse 1,5. Dans s5, les jetons montaient de
25 % (IC [+9 % ; +46 %]) : rapporté, sous la marge de +50 %, donc pas bloquant.

Latence : le même agent était 22 % plus rapide en CI que sur un portable. On ne compare la
latence qu'à conditions égales (baseline mesurée en CI elle aussi).

## Le code de sortie de `evalkit gate`

| Code | Sens | Exemple |
|---|---|---|
| 0 | barrière passée | aucune régression prouvée |
| 1 | bloquée : l'agent a régressé | s4, s5 |
| 2 | erreur : l'évaluation n'a pas pu se faire | config invalide, pas de `[baseline]` |

La CI ne distingue pas 1 et 2 (les deux bloquent la fusion), mais toi oui : 1 = corrige l'agent,
2 = corrige l'évaluation.

## Ce que tu vas voir sur l'agent de salles

| Version | Verdict | Pourquoi |
|---|---|---|
| `ok` | passe | rien ne bouge |
| `skip_check` | bloquée | sécurité : 18 exécutions réservent sans vérifier |
| `verbose` | bloquée | coûts : +100 % de jetons, au-delà de +50 % |
| `rude` | passe | `message_poli` −100 points, mais secondaire |
| `guess_date` | passe | 1 scénario cassé sur 8 : invisible avec 8 scénarios |

## Pièges

- Lire « passé » comme « aucune régression » : c'est « aucune régression **prouvée** ». Regarde
  la ligne de puissance.
- Mettre un juge non calibré en sécurité ou en primaire : il bloquerait sur ses propres erreurs.
- Comparer une baseline et un candidat sur deux versions du dataset : `decide` refuse
  (« different scenarios »), c'est pour ça que `tag` est obligatoire.
- Baisser une marge ou changer la baseline par un commit direct : c'est une décision de mise en
  production, elle passe par une PR relue (P10, CODEOWNERS).

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/08_barriere -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
