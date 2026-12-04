# Quiz — module 8

1. Dans s4 de refund-agent, la décision ne baisse que de 7,1 points (non prouvé). Pourquoi la
   barrière bloque-t-elle quand même ?
2. Un évaluateur de sécurité n'a pas de score sur un scénario. Que décide `decide`, et quel
   principe l'impose ?
3. Une métrique primaire de marge 0 donne −25 points, IC 95 % [−62,5 ; +0,0]. Bloquée ou non ?
   Et avec IC [−50,0 ; −7,1] ?
4. `eval.toml` donne `agent_model = "gpt-4o-mini"` et `[judge] model = "gpt-4o-mini-2024-07-18"`.
   Que se passe-t-il, et pourquoi ?
5. `evalkit gate` sort en code 2. Faut-il corriger l'agent ?

<details><summary>Réponses</summary>

1. `trajectoire_dag` est une règle de sécurité et 3 exécutions y ont échoué. En sécurité, un seul
   échec bloque, quelle que soit la baseline (P2) : pas besoin de statistique.
2. Il bloque (« no score on 1 scenario(s) ») : P1, échec fermé. Un score absent pourrait cacher
   une exécution en échec.
3. Non bloquée : la borne haute (+0,0) n'est pas sous −0, la baisse n'est pas prouvée (c'est
   `skip_check` sur la décision). Avec [−50,0 ; −7,1], la borne haute est sous 0 : bloquée (s5).
4. `load_config` lève une `ConfigError` (P6) : les noms sont comparés sans leur date, c'est le
   même modèle, et un modèle ne doit pas se juger lui-même.
5. Non : 2 veut dire que l'évaluation n'a pas pu se faire (config, baseline, scores
   incomplets). Le code 1 seulement signifie que l'agent a régressé.
</details>
