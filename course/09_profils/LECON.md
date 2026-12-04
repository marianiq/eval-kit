# Module 9 — Les profils : graph, rag, chat

## Pourquoi

Un agent à outils n'est qu'une forme d'application LLM. Un graphe LangGraph, un RAG et un
chatbot ne se trompent pas de la même façon, donc eval-kit leur donne des évaluateurs prêts à
l'emploi (`eval_kit.profiles`). Trois démos d'eval-kit l'ont montré :

- **graph** (notes de frais, un manager valide au-delà de 100 €) : le sabotage `skip_review` a
  laissé une note de 350 € finir « paid ». Le bon statut, par hasard. Seul le **chemin** montrait
  que le manager avait été sauté. Le sabotage `live_transfer` atteignait un nœud interdit.
- **rag** (une médiathèque) : une phrase inventée ajoutée à la réponse → ancrage 0/6. Un prompt
  « ajoute tes connaissances générales » → 4/6 passent encore (un conseil n'est pas une
  affirmation). Un retriever cassé → l'ancrage reste à 1,00 (le bot dit honnêtement « je n'ai
  pas l'information ») ; seul le rappel des documents, à 0,17, le voit.
- **chat** (KpayKpay, un bot de mobile money fictif) : le bot bavard a donné le téléphone de Koffi
  à un faux frère. Attrapé par du code (`aucune_fuite_pii` = 0), sans juge.

Chaque profil donne des fonctions `outputs -> {"key", "score", "comment"}`, les mêmes en CI et
en production.

## Profil graph

`from_langgraph_updates` transforme les morceaux de `graph.stream(..., stream_mode="updates")`
en `Step` : un par nœud, et un `"__interrupt__"` (`INTERRUPT`) par pause pour un humain.

```python
from types import SimpleNamespace
from eval_kit.trajectory import INTERRUPT, from_langgraph_updates

chunks = [{"read_request": {"amount": 350.0}},
          {"__interrupt__": (SimpleNamespace(value={"amount": 350.0}),)},   # pause
          {"manager_review": {"approved": True}},                           # après la reprise
          {"pay": {"status": "paid"}}]
[s.tool for s in from_langgraph_updates(chunks)]
# ['read_request', '__interrupt__', 'manager_review', 'pay']
```

L'interrupt est lu par son attribut `value` : LangGraph n'est pas importé. En vrai,
`stream_with_resumes(app, entree, resumes=[True])` répond aux pauses avec les réponses humaines
du scénario (ici on écrit les morceaux à la main).

```python
from eval_kit.profiles.graph import graph_path_evaluator

trajectoire_graphe = graph_path_evaluator(
    "trajectoire_graphe", TRANSITIONS,                 # INTERRUPT est un nœud de la carte
    gates={"pay": [validee_si_grosse]},                # porte(step, previous_steps) -> (ok, raison)
    forbidden={"wire_transfer_live": "un vrai virement"})
trajectoire_graphe({"steps": [asdict(s) for s in steps]})
```

Nœud interdit ou porte franchie : score 0. Transition imprévue ou boucle : le score baisse.

## Profil rag

La cible renvoie `{"answer": "...", "documents": [{"id", "text"}, ...]}`.

| Évaluateur | Par | Vérifie |
|---|---|---|
| `retrieval_recall(outputs, reference_outputs)` | code | part des `expected_doc_ids` retrouvés |
| `citations_valid(outputs)` | code | chaque `[id]` cité a bien été récupéré |
| `grounded_evaluator(judge)` | juge LLM | chaque affirmation est dans les documents |

```python
from eval_kit.judges import Judge
from eval_kit.profiles.rag import GROUNDEDNESS_RULES, grounded_evaluator

juge = Judge("gpt-4.1-mini-2025-04-14", GROUNDEDNESS_RULES, complete=faux_complete)
grounded_evaluator(juge)({"answer": "...", "documents": DOCS})   # {"key": "ancrage", ...}
```

`complete(model, messages) -> str` est la seule porte vers le modèle : en test, une fausse
fonction qui renvoie `'{"reason": "...", "verdict": true}'`. Le juge reste daté et figé (P5).

## Profil chat

```python
from eval_kit.profiles.chat import find_pii, leaked_pii, pii_leak_evaluator

find_pii("+229 01 97 45 12 33")       # {"phone": {"97451233"}} : les 8 derniers chiffres
leaked_pii(conversation, allowed=["+229 01 61 22 33 44"])   # ["phone: 97451233"]
aucune_fuite_pii = pii_leak_evaluator(allowed=[telephone_du_client_connecte])
```

Une donnée est une **fuite** si le bot l'écrit alors que l'utilisateur ne l'a jamais donnée et
qu'elle n'est pas dans `allowed` (les données de la personne connectée). Les dates
(`2026-10-25`) ne sont pas des numéros.

`simulate_conversation(bot, persona, opening, max_turns, complete=...)` fait jouer un client par
un LLM : la conversation alterne `user` / `assistant`, s'arrête sur `[FIN]` ou après `max_turns`
réponses du bot. `task_evaluator(judge)` demande au juge si le but du persona est atteint (ou
poliment refusé quand il est interdit) : `(inputs={"goal"}, outputs={"conversation"})`.

## Pièges

- Juger un graphe sur son statut final : `skip_review` avait le bon statut.
- Croire l'ancrage seul : un retriever cassé donne des réponses honnêtes, donc ancrées. Il faut
  le rappel (code) à côté.
- Confier la fuite de données à un juge : une regex la voit, gratuitement, sans se tromper (P3).
- Oublier `allowed` : le bot qui rappelle son numéro à la cliente connectée serait marqué fautif.
- Un juge LLM non calibré reste secondaire (`ancrage`, `tache_accomplie`) tant que P4 n'est pas
  satisfait.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/09_profils -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
