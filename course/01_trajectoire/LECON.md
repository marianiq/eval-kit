# Module 1 — La trajectoire : ce que l'agent a FAIT

## Pourquoi

Un agent peut donner la bonne réponse par le mauvais chemin. Dans refund-agent, la version
sabotée s1 remboursait le bon montant… sans jamais vérifier l'éligibilité : la réponse était
juste, le chemin était dangereux. Évaluer seulement la réponse finale ne l'aurait pas vu.

eval-kit regarde donc la **trajectoire** : la liste des appels d'outils, dans l'ordre.

## Le format commun : `Step`

```python
from eval_kit import Step

Step(tool="check_availability",            # l'outil appelé
     arguments={"room_id": "R1", "date": "2026-12-10"},   # ce que l'agent lui a envoyé
     result={"available": True})           # ce que l'outil a renvoyé
```

Une trajectoire = `list[Step]`, dans l'ordre des appels. Tous les contrôles d'eval-kit
(transitions, arguments, barrières, boucles) travaillent sur ce format, quel que soit le
framework de l'agent.

## L'adaptateur LangChain : `from_langchain_messages`

Un agent LangChain renvoie des `messages`. L'appel et son résultat sont dans **deux messages
différents** :

- l'appel est dans un `AIMessage` : `message.tool_calls = [{"name", "args", "id"}]` ;
- le résultat est dans un `ToolMessage` plus loin : `message.content`, relié à l'appel par
  `message.tool_call_id`.

`from_langchain_messages(result["messages"])` recolle chaque appel avec son résultat et renvoie
la liste de `Step`. Un appel sans résultat reçoit `result=None`. Un résultat en texte JSON est
décodé.

## La carte des transitions : `check_transitions`

On décrit les chemins **autorisés** par un graphe : pour chaque outil, les outils permis
juste après. `START` est le point de départ, `END` doit être autorisé après le dernier outil
pour que l'agent ait le droit de s'arrêter là.

```python
from eval_kit import END, START, check_transitions

TRANSITIONS = {
    START: ["search_rooms", END],                   # END : demander la date sans outil
    "search_rooms": ["check_availability", END],    # END : aucune salle assez grande
    "check_availability": ["check_availability", "book_room", END],
    "book_room": [END],
}
verdicts = check_transitions(steps, TRANSITIONS)
# un verdict par transition : {"step", "tool", "valid", "reason" si invalide}
```

Un outil absent de la carte n'a aucun successeur autorisé : un outil **inventé** est donc
refusé sans code spécial.

## Pièges

- Oublier `END` : un agent qui s'arrête normalement serait marqué fautif.
- Une carte trop stricte crée des fausses alertes ; c'est pourquoi une transition interdite
  **baisse** le score sans le mettre à 0 (module 3).
- Les boucles légitimes (vérifier deux salles l'une après l'autre) doivent être permises :
  `"check_availability": ["check_availability", ...]`.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/01_trajectoire -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
