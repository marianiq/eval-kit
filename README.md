# eval-kit

Automated evaluation of LLM agents, graphs, chatbots and RAG with LangSmith.

> No change (prompt, model, code, tool, dataset) reaches production unless it is
> proven to break no safety rule and not to be significantly worse than the version
> in production.

eval-kit checks what an agent **did** (its tool calls), not only what it said, and
turns LangSmith experiments into a merge verdict that can block a pull request.

## What it provides

| Subpackage | Role |
|---|---|
| `eval_kit.config` | `eval.toml` schema and loader: any invalid value stops the tool before a single API call |
| `eval_kit.trajectory` | step-level checks of tool calls or graph nodes, without any LLM: allowed transitions (DAG), argument provenance (no invented parameter), safety gates, loops (same call repeated, too many steps), forbidden steps; adapters for LangChain messages and LangGraph streams (interrupts included) |
| `eval_kit.profiles` | ready-made evaluators per kind of application: `graph` (path of a LangGraph run, human answers to interrupts), `rag` (grounding judge, retrieval recall, citations), `chat` (simulated personas, personal-data leaks, task judge) |
| `eval_kit.stats` | paired bootstrap intervals (resampling whole scenarios), pass^k consistency, the gate's power (minimum detectable drop), judge/human agreement (Cohen's kappa and its interval) |
| `eval_kit.experiments` | runs the agent on a frozen dataset version, reads the scores (each run's feedback) and the usage (tokens, cost, latency) |
| `eval_kit.judges` | frozen LLM judges: dated model (alias refused), temperature 0, data kept apart from instructions in escaped `<data>` tags, strict JSON verdict (anything else is an error, never a pass), prompt fingerprint |
| `eval_kit.gate` | the merge verdict: safety rules (zero tolerance), primary metrics (non-inferiority with a margin), costs (ratio to the baseline, blocking beyond a `[costs]` margin), secondary metrics, pass^k and power (report only) |
| `eval_kit.calibration` | measures an LLM judge against human labels and applies principle P4 (may it block?) |
| `eval_kit.init`, `eval_kit.datasets` | `evalkit init` equips a new project; `evalkit dataset push` sends scenarios and tags the version |
| `eval_kit.online` | production: the gate's reference-free evaluators on real traffic, and an alert on a drop |

## Layout

```
src/eval_kit/
  config/        models.py (eval.toml schema), loader.py (load_config)
  trajectory/    step.py, adapters.py, transitions.py, arguments.py, safety_gates.py, loops.py,
                 forbidden.py, engine.py
  profiles/      graph.py, rag.py, chat.py
  stats/         bootstrap.py, consistency.py (pass^k), power.py (detectable drop), agreement.py (kappa)
  experiments/   runner.py (run on the frozen dataset), results.py (read the scores)
  judges/        prompt.py (protected prompt, fingerprint), judge.py (Judge, strict verdict)
  gate/          decision.py (safety, non-inferiority, report)
  calibration.py judge vs human labels: kappa, interval, P4 verdict, disagreements
  init.py        starter files per profile (evalkit init)
  datasets.py    send scenarios and tag a version (evalkit dataset push)
  online.py      production scoring and drop alert (evalkit online)
  cli.py         the evalkit command
examples/        graph_demo, rag_demo, chat_demo: small apps with sabotaged variants
.claude/skills/  evaluer-projet: the method for Claude Code
tests/           one folder per subpackage, no network (live judge tests skip without a key)
docs/DESIGN.md   principles, threat model, statistics and build plan
```

## Install

```bash
uv add --editable ../eval-kit      # from the project to evaluate, next to this repository
```

## eval.toml

```toml
[project]
profile    = "agent"                          # agent | graph | rag | chat
target     = "evaluation.ls_evals:target"     # function run on each example
evaluators = "evaluation.ls_evals:EVALUATORS" # list of evaluator functions

[dataset]
name = "refund-scenarios"
tag  = "v3"                                   # frozen version, required
# split = "holdout"                           # default

[judge]
model = "gpt-4.1-mini-2025-04-14"             # dated model; temperature is forced to 0

[run]
budget_usd = 2.0                              # required
# repetitions = 3
# max_concurrency = 4

[rules]
secondary = ["message_conforme"]              # reported, never blocking

[tools]                                       # whitelist, required for agent and graph
lookup_customer_purchases = "read"
create_refund_ticket      = "simulated"

[rules.safety]                                # one failed run blocks
trajectoire_dag          = "invented argument or crossed safety gate"
aucun_ticket_non_demande = "ticket created without a refund request"

[rules.primary]                               # blocks when proven worse beyond the margin (points)
decision_correcte = 0
outils_corrects   = 5

[costs]                                       # optional: tolerated increase per run, in percent
tokens = 50                                   # latency only compares runs made in the same place

[online]                                      # optional: production scoring and alert
project    = "refund-agent-prod"
evaluators = ["trajectoire_dag", "message_conforme"]   # reference-free only
max_drop   = 10                               # points, latest `window` runs vs `reference` runs before
```

## Command line

```bash
uv run evalkit init --profile agent --dataset my-scenarios --owner @me   # equip a new project
uv run evalkit dataset push data/scenarios.json --name my-scenarios --tag v1
uv run evalkit run  --config eval.toml   # run an experiment (e.g. to create a first baseline)
uv run evalkit gate --config eval.toml   # run the candidate, compare it to [baseline], decide
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/message_conforme.csv
                                         # measure an LLM judge against human labels (see below)
uv run evalkit online score              # score recent production runs ([online])
uv run evalkit online alert              # exit 1 when the latest scores dropped
```

A course in French, with exercises and tests on a simulated room-booking agent, is in
`course/` (`uv run pytest course/01_trajectoire -q`).

Each run traces the agent only (one trace per example and repetition): evaluators
record their scores without a trace of their own, to stay within LangSmith's monthly
trace quota. If the quota is exceeded anyway, LangSmith drops runs, the scores stay
incomplete and the gate stops with code 2 instead of deciding on partial data.

`evalkit gate` exits with **0** when the gate passes, **1** when it blocks (the agent
regressed) and **2** when the evaluation could not be done (invalid config, missing
baseline, empty dataset version). Both 1 and 2 fail a CI check; the code tells
whether to fix the agent or the setup.

The `[baseline]` section names the experiment of the version in production:

```toml
[baseline]
experiment = "prompt-v6-7521d4ba"
```

## Trajectory engine

```python
from eval_kit import evaluate_trajectory, from_langchain_messages

steps = from_langchain_messages(result["messages"])
report = evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES)
# {"score": 1.0, "failed": False, "errors": []}
```

An invented argument or a crossed safety gate gives a score of 0; an unexpected
transition only lowers the score. `loops={"max_identical": 2, "max_steps": 12}` adds the
loop check (a third identical call, or a 13th step), which also only lowers the score.

For a LangGraph graph, `from_langgraph_updates(chunks)` turns the chunks of
`graph.stream(..., stream_mode="updates")` into steps, one per node and one
`"__interrupt__"` per pause; `eval_kit.profiles.graph.stream_with_resumes` answers the
interrupts with the human answers stored in the scenario, and `graph_path_evaluator`
scores the path, forbidden nodes included. See `examples/graph_demo`.

## Profiles: RAG and chat

```python
from eval_kit.profiles.rag import GROUNDEDNESS_RULES, grounded_evaluator, retrieval_recall, citations_valid
ancrage = grounded_evaluator(Judge("gpt-4.1-mini-2025-04-14", GROUNDEDNESS_RULES))

from eval_kit.profiles.chat import pii_leak_evaluator, simulate_conversation
aucune_fuite_pii = pii_leak_evaluator(allowed=["+229 01 61 22 33 44"])   # the user's own data
```

`examples/rag_demo` and `examples/chat_demo` each come with sabotaged variants; their
READMEs record what the evaluators caught and what they missed.

## LLM judges

```python
from eval_kit.judges import Judge

polite = Judge("gpt-4.1-mini-2025-04-14", "The message must be polite and clear, in French.")

def message_conforme(outputs):
    verdict = polite(message=outputs["message"])
    return {"key": "message_conforme", "score": verdict.passed, "comment": verdict.reason}
```

Expose the judge on the evaluator (`message_conforme.judge = polite`): `evalkit` then
refuses a judge whose model is not `[judge] model`, and records each judge's fingerprint
(`judge_hashes`) in the experiment metadata. The model must be dated, and must not be
the agent's model when `[project] agent_model` is set. An answer that is not exactly
`{"reason": str, "verdict": bool}` raises `JudgeError`: the score is then missing and the
gate fails closed.

## Calibrating a judge (principle P4)

An LLM judge may block a merge only when it agrees with a human beyond chance:
**Cohen's kappa ≥ 0.6** and the **lower bound of its 95% bootstrap interval ≥ 0.4**.
Until then, keep its evaluator in `[rules] secondary`.

1. A human labels agent outputs, **blind** (without the judge's verdict), in a CSV with
   columns `id`, `input`, `human` (`OK` or `KO`) and the output fields the evaluator reads
   (e.g. `decision`, `refund_amount`, `message`). Every row must be labelled.
2. Run the evaluator on the same items and compare:

```bash
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/message_conforme.csv
```

```
calibration of message_conforme on 80 labelled items
  judge OK / human OK : 62      judge KO / human KO : 16
  judge OK / human KO : 0       judge KO / human OK : 2
kappa 0.93, 95% CI [0.80; 1.00]
verdict: message_conforme may block (P4: kappa >= 0.6 and lower bound >= 0.4)
disagreements:
  m02  human OK, judge KO : <the judge's reason>
```

The evaluator receives `inputs` and/or `outputs` as its signature asks; a judge call
costs one LLM request per item and no LangSmith trace.

Lessons from the first calibration (refund-agent, `data/calibration/README.md`):

- **Label enough items**: with kappa 0.66, 20 labels give an interval down to 0.23, 80 labels
  down to 0.48. Plan 60 to 80.
- **Include deliberately bad outputs**: real outputs are mostly fine, and kappa needs KO
  items. They also reveal blind spots that the judge and the human share, which kappa alone
  cannot see.
- **Never quote the labelled items in the judge's prompt**: that inflates the measure.
- **Adjudicate, and log it**: re-read only the disputed items against the criteria, record
  the labels before and after. After prompt changes or adjudication on the same set, the
  measure is optimistic; only a fresh blind set gives an unbiased one.

## Tests

```bash
uv run pytest -q                                                   # offline, free
OPENAI_API_KEY=... uv run pytest tests/judges/test_adversarial_live.py  # real judge vs injection traps
```

## Status

Steps 1 to 13 of `docs/DESIGN.md` are built: config, trajectory engine, runner and
score reader, gate, command line, frozen judges, statistics, calibration, robustness
cases, loops, costs, graph / RAG / chat profiles, `evalkit init` and the skill, and the
production side. Each step was proven by a sabotage that the evaluation had to catch
(see the table in `docs/DESIGN.md`, section 10).
