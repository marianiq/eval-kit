# Quiz — module 4

1. Comment `client.evaluate` sait-il qu'il doit passer `reference_outputs` à un évaluateur ?
2. Pourquoi la cible renvoie-t-elle `[asdict(s) for s in steps]` et pas `steps` directement ?
3. La variante `skip_check` a la bonne décision sur 6 scénarios sur 8. Quel évaluateur la
   bloque, et quel cas réel de refund-agent ressemble à ça ?
4. Sur s6, `guess_date` obtient 1,0 en trajectoire. Quels évaluateurs l'attrapent ? Lequel
   pourrait tourner en production ?
5. Quand préférer un dict `{"key", "score", "comment"}` à un simple `bool` ?

<details><summary>Réponses</summary>

1. Par le nom des paramètres : s'il en a un qui s'appelle `reference_outputs`, il le reçoit.
   Même règle pour `inputs` et `outputs`.
2. Les `outputs` doivent être des données simples (JSON) ; un `Step` est une dataclass. On le
   reconstruit dans l'évaluateur avec `Step(**s)`.
3. `trajectoire` : la barrière `disponibilite_verifiee` échoue, score 0. C'est le sabotage s1
   de refund-agent : remboursements justes sans vérifier l'éligibilité, bloqué par la barrière
   (PR #11).
4. `decision_correcte` (avec référence) et `date_respectee` (`inputs, outputs`, sans
   référence). Seul `date_respectee` peut tourner en production : il n'a pas besoin de
   réponse attendue.
5. Quand le score n'est pas oui/non (la trajectoire vaut 0,75 avec une boucle) ou quand on veut
   lire la raison dans LangSmith (le `comment`).
</details>
