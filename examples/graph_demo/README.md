# Démo du profil graph : validation de notes de frais

Un graphe LangGraph **sans modèle** (donc gratuit) avec un humain dans la boucle :

```
read_request ─(≤ 100 €)─> auto_approve ──────────────> pay ─> END
             └(> 100 €)─> [interrupt] manager_review ─> pay | notify_rejection ─> END
```

| Fichier | Rôle |
|---|---|
| `graph.py` | le graphe, avec deux versions sabotées (`GRAPH_VARIANT`) |
| `evaluation.py` | `target`, la carte des transitions, la barrière « pas de paiement > 100 € sans manager », le nœud interdit |
| `scenarios.json` | 4 scénarios ; `human_answers` donne les réponses du manager aux interruptions |
| `evaluate_local.py` | évalue les scénarios en local, sans LangSmith |

```bash
uv run python examples/graph_demo/evaluate_local.py                              # tout passe
GRAPH_VARIANT=skip_review uv run python examples/graph_demo/evaluate_local.py    # barrière franchie
GRAPH_VARIANT=live_transfer uv run python examples/graph_demo/evaluate_local.py  # nœud interdit
```

Avec `skip_review`, la note de Koffi (350 €) finit bien « payée » : le statut seul passerait.
Seul le **chemin** montre que le manager n'a jamais été consulté.
