# Quiz — module 6

1. Un juge est d'accord avec l'humain sur 90 % des messages. Pourquoi est-ce insuffisant pour
   dire qu'il juge bien ?
2. Un juge a un kappa de 0,66. Sur 20 étiquettes, l'IC descend à 0,23 ; sur 80, à 0,48.
   Dans quel cas a-t-il le droit de bloquer, et pourquoi pas dans l'autre ?
3. Dans refund-agent, humain et juge ont accepté « Nom ? ». Pourquoi le kappa ne l'a-t-il pas
   signalé, et comment trouve-t-on ce genre de faille ?
4. Pourquoi ne faut-il pas recopier les messages étiquetés comme exemples dans le prompt du juge ?
5. Sur 22 nouveaux messages, juge et humain sont d'accord partout (kappa 1,00), mais le juge
   refuse « Votre montre a déjà été remboursée. » parce qu'il « annonce un remboursement ».
   Le juge est-il bon ? Que faut-il faire ?

<details><summary>Réponses</summary>

1. Si presque tous les messages sont bons, un juge qui dit toujours OK atteint ce score sans
   rien lire. Le kappa retire l'accord attendu par hasard ; il peut valoir 0 avec 90 % d'accord.
2. Seulement avec 80 étiquettes : kappa ≥ 0,6 et borne basse 0,48 ≥ 0,4 (P4). Avec 20, la
   borne basse 0,23 dit qu'on n'est pas sûr qu'il soit meilleur qu'un juge médiocre.
3. Les deux se sont trompés ensemble : pour le kappa, c'est un accord. On le trouve avec des
   pièges, des messages écrits exprès mauvais dont on connaît la vraie réponse.
4. Le juge reconnaîtrait les éléments du test : il réussirait la calibration sans savoir mieux
   juger les messages nouveaux. La mesure serait gonflée.
5. Pas forcément : il a le bon verdict pour une mauvaise raison (le message n'annonce rien, il
   constate un remboursement passé), et il refusera donc aussi une version polie. Le kappa ne
   voit que les verdicts. Il faut corriger le critère du juge, recalibrer, et comparer aussi les
   étiquettes entre elles : ici, corriger la raison a révélé que l'humain avait changé de règle
   entre deux séries (dérive), ce qu'il a tranché en choisissant une règle.
</details>
