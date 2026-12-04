# Quiz — module 10

1. Tu lances `init_project` dans un dossier qui a déjà un `eval.toml`. Que se passe-t-il pour
   les cinq autres fichiers ?
2. `{"people": 4, "date": "2026-12-10"}` est déjà dans le dataset. On pousse
   `{"date": "2026-12-10", "people": 4}` puis `{"people": 4, "date": "2026-12-10",
   "failing_tools": ["check_availability"]}`. Combien d'exemples sont ajoutés ?
3. Pourquoi `decision_correcte` ne peut-elle pas tourner dans `score_production` ?
4. Les 20 derniers runs passent de 95 % à 90 %, `max_drop = 10`. Alerte ? Et de 95 % à 30 % ?
5. En production, une demande polie finit en `need_more_info`. Aucun évaluateur en ligne ne
   proteste. Que faire de ce cas ?

<details><summary>Réponses</summary>

1. Rien n'est écrit : `InitError` liste ce qui existe déjà, et aucun fichier n'est créé
   (échec fermé). `force=True` pour écraser volontairement.
2. Un seul : le premier est le même scénario (ordre des clés ignoré), le second est un autre
   scénario (un outil en panne).
3. Elle a un paramètre `reference_outputs` : il n'existe pas de réponse attendue pour un vrai
   client. `score_production` lève une `RunError`.
4. −5 points : pas d'alerte, c'est dans la tolérance. −65 points : `ALERT`, et
   `evalkit online alert` sort en code 1.
5. Le mettre en annotation humaine : quelqu'un décide de la bonne réponse, puis, après
   relecture, le scénario entre dans le dataset (dev ou holdout). Jamais directement.
</details>
