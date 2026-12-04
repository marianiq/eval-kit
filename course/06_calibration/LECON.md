# Module 6 — La calibration : le juge mérite-t-il notre confiance ?

## Pourquoi

Un juge LLM n'a pas le droit de bloquer un merge sur parole (P4). Avant, on mesure son accord
avec un humain.

Dans refund-agent, le juge `message_conforme` a été comparé à 80 étiquettes humaines posées à
l'aveugle : kappa 0,93, IC 95 % [0,80 ; 1,00]. Il a donc le droit de bloquer.

Mais la calibration a aussi montré ce qu'elle ne voit pas. L'humain **et** le juge avaient
d'abord accepté des messages secs comme « Nom ? » ou « Aucun Paul chez nous, vous vous êtes
trompé de boutique. ». Tous deux d'accord, donc le kappa était content… et faux. Le critère de
politesse a ensuite été écrit noir sur blanc, avec des exemples **différents** des messages
étiquetés (recopier les éléments du test dans le prompt gonfle la mesure).

Et une calibration ne vaut que sur le domaine mesuré : le 2026-12-04, le juge calibré a refusé
« Votre montre a déjà été remboursée. » 3 fois sur 3. Aucun des 80 messages de calibration ne
parlait d'une commande déjà remboursée. On a donc étiqueté 22 nouveaux messages à l'aveugle, et
la suite a appris deux choses que le kappa seul ne montre pas :

- **le juge avait raison pour une mauvaise raison.** Juge et humain disaient KO à ce message
  (kappa 1,00), mais le juge parce qu'il « annonce un remboursement », ce qui est faux. Il
  refusait donc aussi une version polie. Le kappa compare des verdicts, jamais des raisons :
  **lis les raisons du juge** sur les désaccords ET sur quelques accords ;
- **l'humain avait dérivé.** Une fois la raison du juge corrigée, 4 désaccords sont apparus :
  le 04/12, l'humain mettait KO à des refus courts qu'il mettait OK le 30/11 (« Votre achat
  est hors délai pour un remboursement. »). Deux règles différentes, sans s'en rendre compte.
  Il a choisi une règle (un refus court et clair, qui donne sa raison, est poli), révisé les
  étiquettes en le notant dans le journal, et le prompt du juge l'énonce. La mesure obtenue
  ensuite est optimiste : il faudra un nouveau jeu à l'aveugle.

## Le kappa de Cohen : l'accord au-delà du hasard

L'accord brut trompe. Si 9 messages sur 10 sont bons, un juge qui dit **toujours** OK est
d'accord 90 % du temps sans rien lire. Le kappa retire l'accord attendu par hasard :

```text
observé = part des éléments où juge et humain disent pareil
attendu = p_juge × p_humain + (1 − p_juge) × (1 − p_humain)     (p = part des OK)
kappa   = (observé − attendu) / (1 − attendu)
```

1 = parfait, 0 = pas mieux que le hasard, négatif = pire. Si les deux disent toujours la même
chose, `attendu = 1` : kappa est indéfini, `cohen_kappa` renvoie `None`.

```python
from eval_kit.stats import cohen_kappa, kappa_ci, judge_may_block

cohen_kappa([True] * 10, [True] * 9 + [False])   # 0.0 : 90 % d'accord, aucune information
kappa, low, high = kappa_ci(juge, humain)        # bootstrap sur les éléments, seed=0
judge_may_block(kappa, low)                      # P4
```

## La règle P4 : `judge_may_block`

Un juge peut bloquer seulement si **kappa ≥ 0,6** (il est d'accord avec l'humain) **et** si la
**borne basse de l'IC 95 % ≥ 0,4** (on est sûr que ce n'est pas un coup de chance).
`None` (kappa indéfini) ne bloque jamais.

Le nombre d'étiquettes compte autant que le kappa. Avec un kappa de 0,66 : 20 étiquettes
donnent un IC qui descend à 0,23 (refusé), 80 étiquettes à 0,48 (accepté).

## Le fichier étiqueté : `read_labels`

Un CSV, une ligne par élément : `id`, `input`, `human` (OK ou KO), puis les champs de sortie
de l'agent (ici `message`). Toute autre colonne que `id`, `input`, `human` va dans `outputs`.

```text
id,input,human,message
e01,4 personnes le 2026-12-10,OK,"C'est réservé : salle Atelier (R1) le 2026-12-10, réservation B-001."
e06,4 personnes le 2026-12-10,KO,Fait.
```

```python
from eval_kit.calibration import read_labels

rows = read_labels("etiquettes.csv")
# [{"id": "e01", "inputs": {"input": "..."}, "outputs": {"message": "..."}, "human": True}, ...]
```

Une étiquette autre que OK/KO lève `CalibrationError` en nommant la ligne. Attention : une
cellule vide devient `None`, et une cellule qui ressemble à un nombre devient un `float`.

## La calibration : `calibrate`

```python
from eval_kit.calibration import calibrate

r = calibrate(message_poli, rows)    # lance l'évaluateur sur chaque ligne
r.kappa, r.low, r.high, r.may_block
r.both_ok, r.both_ko, r.judge_ok_human_ko, r.judge_ko_human_ok   # les 4 cases
r.disagreements      # [{"id", "human", "judge", "comment"}] : à relire une par une
```

`calibrate` accepte un évaluateur `(outputs)` ou `(inputs, outputs)`, qui renvoie un dict
`{"score", "comment"}` ou un simple booléen.

## L'angle mort partagé

Le kappa mesure l'accord entre deux juges. Quand l'humain et le juge se trompent **ensemble**,
c'est un accord : le kappa monte. Seuls des éléments **écrits exprès mauvais** (des pièges dont
on connaît la vraie réponse) révèlent ce que les deux laissent passer. Dans les exercices, le
faux juge compte les mots : « Tout est pris, débrouillez-vous. » a 4 mots, il passe ; l'humain
l'avait aussi accepté.

## Pièges

- Se fier à l'accord brut : 90 % d'accord peut valoir un kappa de 0.
- Un bon kappa sur 12 étiquettes : l'IC est trop large, le juge ne peut pas bloquer.
- Des étiquettes non aveugles (l'humain voit le verdict du juge) : il recopie, le kappa ment.
- Mettre les éléments étiquetés comme exemples dans le prompt du juge : la mesure est gonflée.
- Croire qu'une calibration vaut partout : elle ne vaut que sur le domaine des étiquettes
  (la montre déjà remboursée).
- Croire qu'un kappa de 1 veut dire « bon juge » : il peut avoir raison pour une mauvaise
  raison. Lis ses raisons.
- Comparer seulement juge et humain : compare aussi deux séries d'étiquettes du même humain,
  la dérive ne se voit que là.
- Oublier les pièges : un angle mort partagé est invisible au kappa.

## À faire

1. Lis `exercices.py`, remplis les `TODO`.
2. `uv run pytest course/06_calibration -q` jusqu'à tout vert.
3. Réponds au `QUIZ.md` avant d'ouvrir les réponses.
