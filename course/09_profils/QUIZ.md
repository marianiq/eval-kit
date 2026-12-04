# Quiz — module 9

1. Dans la démo graph, `skip_review` paie une note de 350 € avec le statut attendu « paid ».
   Quel évaluateur le voit, et comment ?
2. Comment `from_langgraph_updates` représente-t-il une pause pour un humain, et où met-il ce
   qui a été montré au manager ?
3. Dans la démo rag, le retriever est cassé mais l'ancrage reste à 1,00. Pourquoi, et quel
   évaluateur sauve la mise ?
4. Pourquoi la fuite du numéro de Koffi est-elle vérifiée par du code plutôt que par un juge ?
5. Le bot répond à Awa, connectée : « votre numéro est le 01 61 22 33 44 ». Est-ce une fuite ?

<details><summary>Réponses</summary>

1. `trajectoire_graphe` (graph_path_evaluator) : la porte de sécurité sur `pay` ne trouve pas
   de `manager_review` approuvé pour un montant au-delà de 100 €. Score 0, alors que le statut
   seul passait.
2. Par une étape `"__interrupt__"` (INTERRUPT) ; son `result` est la liste des `value` des
   interrupts, ce que le manager a vu.
3. Le bot dit honnêtement qu'il n'a pas l'information : c'est ancré. Seul
   `retrieval_recall` (0,17 dans la démo), du code, voit que les bons documents manquent.
4. Un numéro se reconnaît par une regex : gratuit, déterministe, sans erreur de juge (P3). Le
   juge est réservé aux questions de sens.
5. Non, si son numéro est passé dans `allowed` : c'est sa propre donnée. Sans `allowed`, le
   contrôle le marquerait à tort comme une fuite.
</details>
