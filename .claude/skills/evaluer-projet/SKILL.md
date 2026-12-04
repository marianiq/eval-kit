---
name: evaluer-projet
description: Équipe un projet LLM (agent à outils, graphe LangGraph, RAG ou chatbot) d'une évaluation automatisée avec eval-kit et LangSmith - eval.toml, évaluateurs, scénarios, baseline, barrière CI - puis prouve par un sabotage que la barrière bloque. À utiliser quand l'utilisateur veut évaluer, tester, mettre une barrière de non-régression ou une CI d'évaluation sur une application LLM.
---

# Évaluer un projet LLM avec eval-kit

But : en moins d'une heure, le projet a un `eval.toml`, des évaluateurs, 10 à 20 scénarios
figés dans LangSmith, une baseline et une barrière CI qui bloque une régression. Suivre les
étapes dans l'ordre ; ne pas passer à la suivante tant que la précédente n'est pas vérifiée.

## 1. Comprendre l'application (lecture seule)

Lire le code et choisir le profil :

| Indice dans le code | Profil |
|---|---|
| `StateGraph`, `interrupt()`, nœuds nommés | `graph` |
| un retriever, une base vectorielle, des documents passés au modèle | `rag` |
| une conversation multi-tours sans outils d'action | `chat` |
| des outils (`@tool`, `tool_calls`) qui agissent | `agent` |

Lister les **outils ou nœuds qui ont un effet réel** (paiement, e-mail, suppression) : ils
iront en `simulated` ou `forbidden` dans `[tools]`, ou dans `FORBIDDEN` pour un graphe.
Demander à l'utilisateur ce qui ne doit **jamais** arriver : ce sont les règles de sécurité.

## 2. Générer les fichiers

```bash
uv add --dev "eval-kit @ git+https://github.com/marianiq/eval-kit"   # ou un chemin local
uv run evalkit init --profile <profil> --dataset <nom>-scenarios --owner @<github>
```

`init` n'écrase rien. Il écrit `eval.toml`, `evaluation/evaluators.py`, `data/scenarios.json`,
`.github/workflows/eval-gate.yml` et `.github/CODEOWNERS`.

## 3. Écrire les évaluateurs : le code d'abord (P3)

- Tout ce qui se vérifie par du code l'est par du code : décision, montant, outils appelés,
  ordre (`TRANSITIONS`), arguments inventés (`ARGUMENTS`), barrières métier (`GATES`),
  boucles (`loops=`), nœuds interdits, rappel des documents, citations, fuites de données.
- Le juge LLM ne sert qu'aux questions de sens (politesse, ancrage, tâche accomplie). Modèle
  **daté** et **différent** de celui de l'application. Il reste `secondary` jusqu'à sa
  calibration (étape 7).
- Écrire des tests unitaires sans modèle pour les barrières (`tests/`) : ils tournent avant
  la barrière payante.

## 4. Écrire les scénarios avec l'utilisateur

10 à 20 scénarios dans `data/scenarios.json` : cas normaux, cas limites, au moins un
scénario par règle de sécurité, et les cas de robustesse (outil en panne, résultat vide,
demande répétée). **C'est l'utilisateur qui fixe chaque référence** : la proposer, ne
jamais la décider seul.

```bash
uv run evalkit dataset push data/scenarios.json --name <nom>-scenarios --tag v1
```

## 5. Baseline

```bash
uv run evalkit run
```

Mettre le nom de l'expérience dans `[baseline] experiment = "..."`, avec un commentaire :
commit, version du prompt, scores obtenus.

## 6. CI

L'utilisateur ajoute lui-même `OPENAI_API_KEY` et `LANGSMITH_API_KEY` dans les secrets du
dépôt (ne jamais saisir une clé à sa place). Rendre les deux jobs obligatoires sur `main`.

## 7. Prouver que la barrière sert à quelque chose

1. **Sabotage** : casser volontairement l'application (prompt qui saute une vérification,
   outil qui invente un résultat, graphe qui saute l'humain) dans une PR brouillon. La
   barrière doit sortir avec le code 1. Fermer la PR sans la fusionner.
2. **Calibration du juge** : construire 20 à 80 réponses à l'aveugle (réelles, altérées,
   écrites à la main), les faire étiqueter OK/KO par l'utilisateur, puis
   `uv run evalkit calibrate --evaluator <juge> --labels <fichier.csv>`. Le juge ne passe en
   `primary` que si kappa ≥ 0,6 et borne basse ≥ 0,4 (P4).

## Ce qu'il ne faut jamais faire

- Baisser une marge, retirer une règle ou changer la baseline sans PR relue (P10).
- Évaluer sur les exemples qui ont servi à régler le prompt (P8 : split `holdout`).
- Laisser passer faute de preuve : score manquant = blocage (P1).
- Changer l'agent pour plaire au juge : si le juge se trompe, on le recalibre.
