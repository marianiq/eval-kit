# Quiz — module 7

1. Pourquoi rééchantillonne-t-on des scénarios entiers et pas des exécutions ?
2. Que veut dire « bootstrap apparié » dans `bootstrap_diff_ci` ?
3. Marge de 5 points. Le candidat fait −7,1 points, IC 95 % [−21,4 ; +0,0]. La barrière de
   qualité bloque-t-elle ? Et que s'est-il passé avec le sabotage s4 de refund-agent ?
4. Sur 3 répétitions, s3 a les notes [1, 0, 1] et s6 [0, 0, 0]. Dans quelle catégorie de
   `consistency` va chacun, et pourquoi pass^k est-il plus dur que la moyenne ?
5. L'agent de salles a 8 scénarios. Pourquoi ne peut-on pas prouver une baisse de 10 points,
   et combien de scénarios faudrait-il ?

<details><summary>Réponses</summary>

1. Les répétitions d'un scénario ne sont pas indépendantes (un cas difficile échoue souvent à
   chaque fois). Les compter comme des cas distincts rend l'intervalle trop étroit.
2. Chaque tirage prend les mêmes scénarios pour la baseline et le candidat : on compare les
   deux versions sur des cas identiques.
3. Non : la borne haute (0,0) n'est pas sous −5 points, la baisse n'est pas prouvée. Le
   sabotage s4 a été bloqué par la règle de sécurité (tolérance zéro, P2), pas par la qualité.
4. s3 est instable (flaky), s6 n'est jamais réussi. pass^k ne compte que les scénarios réussis
   à toutes les répétitions : un client n'a qu'une chance.
5. Avec 8 scénarios, 10 points ne représentent même pas un scénario cassé ; il faut en casser
   3 sur 8 (37,5 points) pour que la baisse soit prouvée. Pour 10 points, il faut 36 scénarios
   (`scenarios_needed(0.10)`).
</details>
