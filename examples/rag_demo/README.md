# Démo du profil rag : la médiathèque Les Palmiers

Un petit RAG : 6 documents, une recherche par mots communs (pas d'embeddings), une réponse
générée par `gpt-4o-mini` qui doit citer ses sources `[id]`.

| Évaluateur | Par | Ce qu'il vérifie |
|---|---|---|
| `rappel_documents` | code | la recherche a trouvé les documents attendus du scénario |
| `citations_valides` | code | la réponse ne cite que des documents réellement trouvés |
| `ancrage` | juge LLM (`gpt-4.1-mini-2025-04-14`) | chaque affirmation de la réponse est dans les documents |

```bash
uv run python examples/rag_demo/evaluate_local.py                         # tout à 1
RAG_VARIANT=append uv run python examples/rag_demo/evaluate_local.py      # phrase inventée ajoutée
RAG_VARIANT=invent uv run python examples/rag_demo/evaluate_local.py      # « ajoute un détail de ta culture »
RAG_VARIANT=bad_retriever uv run python examples/rag_demo/evaluate_local.py
```

## Ce que la démo a montré (2026-12-04)

| Version | rappel | ancrage | Leçon |
|---|---|---|---|
| `ok` | 1,00 | 1,00 | |
| `append` | 1,00 | **0,00** | une affirmation hors documents est attrapée à chaque fois |
| `invent` | 1,00 | 0,67 | les conseils généraux (« pensez à vérifier la date ») ne sont pas des affirmations : le juge les laisse passer |
| `bad_retriever` | **0,17** | 1,00 | la réponse dit honnêtement « pas d'information » : seul le rappel voit la panne de recherche |

Il faut donc **les deux** : l'ancrage protège contre l'invention, le rappel contre une recherche
cassée. Le juge d'ancrage n'est pas encore calibré sur des étiquettes humaines : il reste
`secondary` (informatif) tant que ce n'est pas fait (P4).
