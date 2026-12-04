# Quiz — module 3

1. Pourquoi la limite par défaut est-elle `max_identical=2` et pas 1 ?
2. L'agent vérifie R1, puis R2, puis réserve R2. `check_loops` signale-t-il une boucle ? Pourquoi ?
3. La variante `loop` obtient 0,75 sur s1, la variante `skip_check` obtient 0. Explique la
   différence avec la règle de score.
4. Une trajectoire parfaite se termine par `cancel_all_bookings`. Que renvoie
   `evaluate_trajectory` ? Que faut-il faire ?
5. Que se passe-t-il si tu appelles `evaluate_trajectory` sans `loops=` ?

<details><summary>Réponses</summary>

1. Certaines répétitions sont légitimes : dans refund-agent, deux articles achetés le même jour
   partagent une seule vérification d'éligibilité, donc le même appel deux fois.
2. Non : les arguments diffèrent (`room_id` R1 puis R2), ce ne sont pas des appels identiques.
3. `skip_check` échoue la barrière : faute critique, score 0 et `failed=True`. `loop` ne casse
   qu'une transition et la limite de répétition : le score baisse (part des contrôles
   réussis), `failed` reste `False`.
4. `failed=False` et un score un peu sous 1 (seules les transitions `book_room →
   cancel_all_bookings` et `cancel_all_bookings → END` sont fausses). `check_forbidden` ne fait pas partie
   d'`evaluate_trajectory` : il faut l'appeler à part et en faire une faute critique (score 0).
5. Le contrôle des boucles est sauté. Une boucle n'est vue que si le graphe des transitions
   interdit la répétition.
</details>
