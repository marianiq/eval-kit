# Quiz — module 2

1. La variante `skip_check` réserve R1 sans vérifier. Pourquoi `check_arguments` ne voit-il rien ?
   Quel contrôle l'attrape ?
2. Que renvoie `field_values({"a": [{"room_id": "R1"}, {"b": {"room_id": "R3"}}]}, "room_id")` ?
3. Pourquoi ne peut-on pas écrire une règle de provenance pour l'argument `date` de `book_room` ?
4. Une barrière vérifie seulement « il existe un `check_availability` avant ». Quelle variante
   passe quand même ? Que faut-il ajouter ?
5. Tes tests disent `check_gates(steps, GATES) == []` sur la bonne version. Pourquoi est-ce une
   preuve faible, et comment la renforcer ?

<details><summary>Réponses</summary>

1. La salle réservée (R1) vient bien du résultat de `search_rooms` : l'argument n'est pas inventé.
   Ce qui manque est une **condition métier** (vérifier avant de réserver) : c'est `check_gates`
   avec la barrière `disponibilite_verifiee`.
2. `['R1', 'R3']` : la fonction descend dans les listes et les dicts, à toute profondeur.
3. La date vient de l'utilisateur, pas du résultat d'un outil. `check_arguments` ne compare
   qu'avec des résultats d'outils ; une date inventée se voit en comparant avec les `inputs`
   (module 4).
4. `ignore_unavailable` (la vérification a eu lieu, elle a répondu « prise »). Il faut exiger la
   même salle, la même date et `available is True`.
5. Un dictionnaire `GATES` vide donne aussi `[]`. Il faut aussi vérifier qu'au moins une
   barrière a tourné (ex. un verdict sur s1) et qu'une version sabotée est bien attrapée.
</details>
