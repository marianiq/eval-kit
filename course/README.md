# Cours : évaluer un agent LLM avec eval-kit

Un cours complet, module par module, sur **toutes** les fonctionnalités d'eval-kit. Chaque
module a une leçon, un quiz, des exercices à trous et des tests qui vérifient tes réponses.
Tout tourne **sans clé API et sans réseau** : gratuit, et aussi souvent que tu veux.

## Le sujet de test : l'agent de salles

`salles/` contient un agent **simulé** (du Python, pas de modèle) qui réserve des salles de
réunion avec 3 outils :

| Outil | Rôle | Risque |
|---|---|---|
| `search_rooms(people)` | les salles assez grandes | lecture |
| `check_availability(room_id, date)` | la salle est-elle libre ? | lecture |
| `book_room(room_id, date, people)` | réserve | **action réelle** |

`SCENARIOS` donne 8 demandes avec leur référence (`decision`, `room_id`, `expected_tools`).
`run_agent(request, variant)` existe en une bonne version (`"ok"`) et 7 versions **sabotées**,
chacune avec un défaut qu'on rencontre avec de vrais modèles :

| Variante | Défaut |
|---|---|
| `skip_check` | réserve sans vérifier la disponibilité |
| `invent_room` | réserve une salle inventée |
| `ignore_unavailable` | réserve une salle déjà prise |
| `guess_date` | invente une date que l'utilisateur n'a pas donnée |
| `loop` | relance la même recherche trois fois |
| `verbose` | deux fois plus de jetons |
| `rude` | messages secs |

Le fil rouge du cours : **chaque évaluation que tu écris doit attraper au moins un sabotage,
sans jamais bloquer la bonne version.**

## Les modules

| # | Module | Ce que tu sauras faire | Durée |
|---|---|---|---|
| 1 | `01_trajectoire` | lire ce que l'agent a fait (`Step`, adaptateur LangChain), écrire la carte des chemins | 45 min |
| 2 | `02_arguments_et_barrieres` | attraper un argument inventé, écrire une barrière métier | 1 h |
| 3 | `03_boucles_et_score` | détecter les boucles et les étapes interdites, comprendre le score d'une trajectoire | 45 min |
| 4 | `04_evaluateurs` | écrire des évaluateurs comme LangSmith les appelle, le code d'abord | 1 h |
| 5 | `05_juges` | construire un juge LLM figé et protégé contre l'injection | 1 h |
| 6 | `06_calibration` | mesurer l'accord juge/humain (kappa) et décider s'il peut bloquer | 1 h |
| 7 | `07_statistiques` | bootstrap apparié, pass^k, puissance : ce qu'un dataset peut prouver | 1 h 15 |
| 8 | `08_barriere` | `eval.toml`, la décision de la barrière, les coûts, les codes de sortie | 1 h |
| 9 | `09_profils` | évaluer un graphe LangGraph, un RAG, un chatbot | 1 h 15 |
| 10 | `10_init_dataset_production` | équiper un projet, envoyer un dataset, surveiller la production | 1 h |
| 11 | `11_projet_final` | assembler une barrière complète qui bloque les 7 sabotages | 1 h 30 |

Au rythme d'**une heure par jour**, compte environ deux semaines.

## Comment travailler

Depuis le dossier `eval-kit` :

```bash
uv run pytest course/01_trajectoire -q        # tes réponses : rouge au début, c'est normal
```

Pour chaque module :

1. Lis `LECON.md`.
2. Remplis les `TODO` de `exercices.py` (chaque trou lève `NotImplementedError`).
3. Relance les tests jusqu'à tout vert.
4. Réponds au `QUIZ.md` **avant** d'ouvrir les réponses.
5. Seulement ensuite, si besoin : `solutions/<module>.py`.

Le cours vérifie ses propres solutions :

```bash
uv run pytest course --solutions -q           # doit toujours être vert
```

## Les 10 principes, à garder en tête

| # | Principe | En une phrase |
|---|---|---|
| P1 | Échec fermé | pas de preuve = blocage |
| P2 | Deux catégories | sécurité (une faute bloque) ≠ qualité (comparée statistiquement) |
| P3 | Le code d'abord | le juge LLM seulement pour les questions de sens |
| P4 | Juge calibré | il ne bloque qu'avec kappa ≥ 0,6 et borne basse ≥ 0,4 |
| P5 | Juge figé | modèle daté, température 0, prompt haché |
| P6 | Juge ≠ agent | un modèle ne se juge pas lui-même |
| P7 | Reproductible | dataset figé par un tag, métadonnées de chaque expérience |
| P8 | Holdout | on ne règle pas le prompt sur les exemples qui décident |
| P9 | Erreur ≠ score | une panne technique n'est pas un échec de l'agent |
| P10 | Seuils relus | baisser une marge passe par une PR relue |

Le détail est dans `docs/DESIGN.md`. Les histoires vraies racontées dans les leçons viennent de
refund-agent et des démos d'eval-kit (`examples/`).
