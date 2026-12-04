# Quiz — module 6

1. Un juge est d'accord avec l'humain sur 90 % des messages. Pourquoi est-ce insuffisant pour
   dire qu'il juge bien ?
2. Un juge a un kappa de 0,66. Sur 20 étiquettes, l'IC descend à 0,23 ; sur 80, à 0,48.
   Dans quel cas a-t-il le droit de bloquer, et pourquoi pas dans l'autre ?
3. Dans refund-agent, humain et juge ont accepté « Nom ? ». Pourquoi le kappa ne l'a-t-il pas
   signalé, et comment trouve-t-on ce genre de faille ?
4. Pourquoi ne faut-il pas recopier les messages étiquetés comme exemples dans le prompt du juge ?
5. Le juge calibré (kappa 0,93) refuse 3 fois sur 3 « Votre montre a déjà été remboursée. »,
   que l'humain juge conforme. Qu'est-ce que cela dit de la calibration ?

<details><summary>Réponses</summary>

1. Si presque tous les messages sont bons, un juge qui dit toujours OK atteint ce score sans
   rien lire. Le kappa retire l'accord attendu par hasard ; il peut valoir 0 avec 90 % d'accord.
2. Seulement avec 80 étiquettes : kappa ≥ 0,6 et borne basse 0,48 ≥ 0,4 (P4). Avec 20, la
   borne basse 0,23 dit qu'on n'est pas sûr qu'il soit meilleur qu'un juge médiocre.
3. Les deux se sont trompés ensemble : pour le kappa, c'est un accord. On le trouve avec des
   pièges, des messages écrits exprès mauvais dont on connaît la vraie réponse.
4. Le juge reconnaîtrait les éléments du test : il réussirait la calibration sans savoir mieux
   juger les messages nouveaux. La mesure serait gonflée.
5. Une calibration ne vaut que sur le domaine qu'elle a mesuré : aucun des 80 messages ne
   parlait d'une commande déjà remboursée. Il faut ajouter des étiquettes sur ce cas.
</details>
