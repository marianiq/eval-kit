# Quiz — module 1

1. Pourquoi évaluer la trajectoire et pas seulement la réponse finale ?
2. Dans LangChain, où se trouve l'appel d'un outil ? Et son résultat ? Qu'est-ce qui les relie ?
3. Que vaut `result` d'un `Step` dont l'outil n'a jamais répondu ?
4. Pourquoi faut-il écrire `END` dans la carte des transitions ?
5. L'agent appelle un outil `delete_all_bookings` qui n'est pas dans la carte. Que se passe-t-il ?

<details><summary>Réponses</summary>

1. Une bonne réponse peut venir d'un chemin dangereux (s1 : remboursement juste sans vérifier
   l'éligibilité). Seule la trajectoire montre ce que l'agent a fait.
2. L'appel dans un `AIMessage` (`tool_calls`), le résultat dans un `ToolMessage` (`content`) ;
   le lien est l'identifiant : `tool_calls[i]["id"] == tool_call_id`.
3. `None`.
4. Pour autoriser l'agent à s'arrêter après cet outil ; sinon un arrêt normal serait une faute.
5. Il n'a aucun prédécesseur qui l'autorise : sa transition est refusée, sans code spécial.
</details>
