# Quiz — projet final

1. Pourquoi `guess_date` passerait-il une barrière qui ne regarderait que `decision_correcte` ?
2. Pourquoi `verbose` n'est-il bloqué par aucun évaluateur de qualité ?
3. `trajectoire` renvoie 0 ou 1 alors que `evaluate_trajectory` donne un score entre 0 et 1.
   Pourquoi ce choix pour une règle de sécurité ?
4. Dans un vrai projet, où mettrais-tu `message_poli` tant que le juge n'est pas calibré ?
5. La bonne version doit passer sa propre barrière. Que signifierait un échec de `barriere("ok")` ?

<details><summary>Réponses</summary>

1. Il ne casse qu'un scénario sur 8 (12,5 points) : avec 8 scénarios, une telle baisse n'est pas
   prouvable, l'intervalle de confiance touche 0. Seule une règle de sécurité (une faute suffit)
   le bloque.
2. Son chemin et ses réponses sont identiques à la bonne version : seul le coût change. D'où la
   marge `[costs]`.
3. Une règle de sécurité bloque à la première exécution fautive : `check_safety` compte les 0.
   Un score partiel (0,67 pour une transition inattendue) n'est pas une violation ; une faute
   critique (argument inventé, barrière franchie) l'est.
4. En `secondary` (affiché, jamais bloquant), jusqu'à kappa ≥ 0,6 et borne basse ≥ 0,4 (P4).
5. Une règle trop stricte ou un évaluateur faux : la barrière bloquerait la production elle-même.
   C'est le premier test à faire avant tout sabotage.
</details>
