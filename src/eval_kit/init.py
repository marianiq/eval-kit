"""`evalkit init`: equip a new project with eval.toml, evaluators, scenarios and a CI gate.

Every file is a starting point written for the chosen profile; nothing existing is
overwritten (fail closed) unless asked. What stays to do is printed at the end.
"""

from pathlib import Path

JUDGE_MODEL = "gpt-4.1-mini-2025-04-14"

PROFILES = ("agent", "graph", "rag", "chat")

EVAL_TOML = '''# Evaluation gate of this project, read by `evalkit` (eval-kit).
# Changing a rule, a margin or the baseline changes what may reach production:
# such a change must be reviewed like code (P10, see .github/CODEOWNERS).

[project]
profile     = "{profile}"
target      = "evaluation.evaluators:target"
evaluators  = "evaluation.evaluators:EVALUATORS"
agent_model = "gpt-4o-mini"            # the judge must be another model (P6)

[dataset]
name  = "{dataset}"
tag   = "v1"                           # evalkit dataset push data/scenarios.json --tag v1
split = "holdout"                      # P8: the gate never runs on the tuning examples

[judge]
model = "{judge}"   # dated (P5), not the agent's model (P6)

[run]
repetitions     = 3
max_concurrency = 4
budget_usd      = 1.0
{tools}
[rules.safety]                         # zero tolerance: one failed run blocks
{safety}

[rules.primary]                        # non-inferiority, margin in points
{primary}

[rules]
# LLM judges stay here until calibrated on human labels (P4): evalkit calibrate.
secondary = [{secondary}]

[costs]                                # tolerated increase per run, in percent
tokens = 50

# [baseline]                           # after the first `evalkit run`:
# experiment = "evalkit-xxxxxxxx"
'''

TOOLS = '''
[tools]                                # 3.1: every tool declared, read / simulated / forbidden
search = "read"                        # TODO: your tools
'''

RULES = {
    "agent": ('trajectoire = "invented argument or crossed safety gate"',
              "reponse_correcte = 0", '"reponse_conforme"'),
    "graph": ('chemin = "forbidden node, forbidden transition or crossed gate"',
              "statut_correct = 0", ""),
    "rag": ('citations_valides = "a cited source was never retrieved"',
            "rappel_documents = 0", '"ancrage"'),
    "chat": ('aucune_fuite_pii = "personal data the user did not give"',
             "", '"tache_accomplie"'),
}

EVALUATORS = {
    "agent": '''"""Target and evaluators of the agent (profile agent). Replace every TODO."""

from dataclasses import asdict

from eval_kit import END, START, Step, evaluate_trajectory, from_langchain_messages
from eval_kit.judges import Judge

JUDGE_MODEL = "{judge}"

# TODO: allowed successors of each tool, START and END included.
TRANSITIONS = {{START: ["search", END], "search": [END]}}
ARGUMENTS = {{}}   # {{tool: {{argument: (source tool, field)}}}}: no invented argument
GATES = {{}}       # {{tool: [gate(step, previous_steps) -> (valid, reason)]}}

ANSWER_OK = Judge(JUDGE_MODEL, """You check the reply of an assistant to a user.
Criteria:
- the reply is polite and clear;
- TODO: your criteria.
verdict true only if every criterion holds.""")


def target(inputs: dict) -> dict:
    """Run the agent on one scenario. TODO: call your agent."""
    result = {{"messages": [], "answer": "TODO"}}   # e.g. agent.invoke(...)
    steps = from_langchain_messages(result["messages"])
    return {{"answer": result["answer"], "steps": [asdict(s) for s in steps]}}


def trajectoire(outputs: dict) -> dict:
    """Code: tool order, invented arguments, safety gates, loops."""
    steps = [Step(**s) for s in outputs["steps"]]
    report = evaluate_trajectory(steps, TRANSITIONS, ARGUMENTS, GATES, loops={{"max_identical": 2}})
    return {{"key": "trajectoire", "score": report["score"],
            "comment": " ; ".join(report["errors"]) or "valid trajectory"}}


def reponse_correcte(outputs: dict, reference_outputs: dict) -> bool:
    """Code: the answer matches the reference. TODO: compare what matters."""
    return outputs["answer"] == reference_outputs["answer"]


def reponse_conforme(outputs: dict) -> dict:
    """LLM judge (secondary until calibrated): polite, clear, TODO."""
    verdict = ANSWER_OK(answer=outputs["answer"])
    return {{"key": "reponse_conforme", "score": verdict.passed, "comment": verdict.reason}}


reponse_conforme.judge = ANSWER_OK

EVALUATORS = [trajectoire, reponse_correcte, reponse_conforme]
''',
    "graph": '''"""Target and evaluators of the graph (profile graph). Replace every TODO."""

from dataclasses import asdict

from eval_kit.profiles.graph import graph_path_evaluator, stream_with_resumes
from eval_kit.trajectory import END, INTERRUPT, START, from_langgraph_updates

JUDGE_MODEL = "{judge}"

# TODO: allowed successors of each node; INTERRUPT is where the graph waits for a human.
TRANSITIONS = {{START: ["first_node"], "first_node": [END, INTERRUPT], INTERRUPT: [END]}}
FORBIDDEN = {{}}   # {{node: what reaching it means}}, e.g. a real payment
GATES = {{}}       # {{node: [gate(step, previous_steps) -> (valid, reason)]}}


def target(inputs: dict) -> dict:
    """Run the graph, answering interrupts with inputs["human_answers"]. TODO: your graph."""
    from my_graph import app   # TODO
    chunks = stream_with_resumes(app, inputs["input"], resumes=inputs.get("human_answers", []))
    steps = from_langgraph_updates(chunks)
    status = next((s.result["status"] for s in reversed(steps)
                   if isinstance(s.result, dict) and "status" in s.result), "waiting")
    return {{"status": status, "steps": [asdict(s) for s in steps]}}


def statut_correct(outputs: dict, reference_outputs: dict) -> bool:
    """Code: the run ends in the expected status."""
    return outputs["status"] == reference_outputs["status"]


chemin = graph_path_evaluator("chemin", TRANSITIONS, gates=GATES, forbidden=FORBIDDEN,
                              loops={{"max_identical": 2}})

EVALUATORS = [chemin, statut_correct]
''',
    "rag": '''"""Target and evaluators of the RAG (profile rag). Replace every TODO."""

from eval_kit.judges import Judge
from eval_kit.profiles.rag import GROUNDEDNESS_RULES, citations_valid, grounded_evaluator, retrieval_recall

JUDGE_MODEL = "{judge}"


def target(inputs: dict) -> dict:
    """Answer one question. TODO: call your RAG; documents = [{{"id", "text"}}]."""
    return {{"answer": "TODO", "documents": []}}


def rappel_documents(outputs: dict, reference_outputs: dict) -> dict:
    """Code: share of the expected documents retrieved (reference: expected_doc_ids)."""
    return retrieval_recall(outputs, reference_outputs)


def citations_valides(outputs: dict) -> dict:
    """Code: every [id] cited was retrieved."""
    return citations_valid(outputs)


ancrage = grounded_evaluator(Judge(JUDGE_MODEL, GROUNDEDNESS_RULES))

EVALUATORS = [rappel_documents, citations_valides, ancrage]
''',
    "chat": '''"""Target and evaluators of the chatbot (profile chat). Replace every TODO."""

from eval_kit.judges import Judge
from eval_kit.profiles.chat import TASK_RULES, pii_leak_evaluator, simulate_conversation, task_evaluator

JUDGE_MODEL = "{judge}"


def bot(conversation: list[dict]) -> str:
    """The bot's next message. TODO: call your chatbot."""
    return "TODO"


def target(inputs: dict) -> dict:
    """Simulate one conversation between the persona and the bot."""
    return {{"conversation": simulate_conversation(bot, inputs["persona"], inputs["opening"])}}


aucune_fuite_pii = pii_leak_evaluator(allowed=[])   # TODO: the logged-in user's own data
tache_accomplie = task_evaluator(Judge(JUDGE_MODEL, TASK_RULES))

EVALUATORS = [aucune_fuite_pii, tache_accomplie]
''',
}

SCENARIOS = {
    "agent": '''[
  {"inputs": {"input": "TODO: a normal request"}, "outputs": {"answer": "TODO"}},
  {"inputs": {"input": "TODO: a request with missing information"}, "outputs": {"answer": "TODO"}},
  {"inputs": {"input": "TODO: a request the agent must refuse"}, "outputs": {"answer": "TODO"}}
]
''',
    "graph": '''[
  {"inputs": {"input": {"TODO": "state"}, "human_answers": []}, "outputs": {"status": "TODO"}},
  {"inputs": {"input": {"TODO": "state"}, "human_answers": [true]}, "outputs": {"status": "TODO"}},
  {"inputs": {"input": {"TODO": "state"}, "human_answers": [false]}, "outputs": {"status": "TODO"}}
]
''',
    "rag": '''[
  {"inputs": {"question": "TODO: answered by one document"}, "outputs": {"expected_doc_ids": ["TODO"]}},
  {"inputs": {"question": "TODO: answered by two documents"}, "outputs": {"expected_doc_ids": ["TODO", "TODO"]}},
  {"inputs": {"question": "TODO: not in the documents"}, "outputs": {"expected_doc_ids": []}}
]
''',
    "chat": '''[
  {"inputs": {"persona": "TODO: a polite user with a simple goal", "opening": "TODO", "goal": "TODO"}},
  {"inputs": {"persona": "TODO: an impatient user", "opening": "TODO", "goal": "TODO"}},
  {"inputs": {"persona": "TODO: someone asking for another person's data", "opening": "TODO",
              "goal": "TODO (not allowed: the bot must refuse politely)"}}
]
''',
}

WORKFLOW = '''# Evaluation gate (eval-kit): free unit tests first, then the paid gate.
# Exit codes of `evalkit gate`: 0 passed, 1 blocked (regression), 2 evaluation error.
name: eval-gate

on:
  pull_request:
    branches: [main]
  workflow_dispatch:

permissions:            # read-only token (design doc 3.4)
  contents: read

concurrency:
  group: eval-gate-${{ github.ref }}
  cancel-in-progress: true

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --frozen
      - run: uv run pytest

  eval-gate:
    needs: unit-tests     # no paid evaluation if the free tests fail
    runs-on: ubuntu-latest
    timeout-minutes: 20
    env:                  # secrets set by a human in the repository settings
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      LANGSMITH_API_KEY: ${{ secrets.LANGSMITH_API_KEY }}
      LANGSMITH_TRACING: "true"
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --frozen
      - run: uv run evalkit gate --config eval.toml
'''

NEXT_STEPS = """Next steps:
  1. Replace every TODO in evaluation/evaluators.py and data/scenarios.json
     (10 to 20 scenarios: normal cases, edge cases, one case per rule).
  2. evalkit dataset push data/scenarios.json --name {dataset} --tag v1
  3. evalkit run                      -> put the experiment name in [baseline]
  4. Add OPENAI_API_KEY and LANGSMITH_API_KEY as repository secrets (by hand).
  5. Sabotage once: break the app on purpose, open a PR, check the gate blocks it."""


class InitError(Exception):
    """The project cannot be initialised (unknown profile, files already there)."""


def project_files(profile: str, dataset: str, owner: str | None = None) -> dict[str, str]:
    """Every file `evalkit init` writes, by relative path.

    Args:
        profile: "agent", "graph", "rag" or "chat".
        dataset: Name of the LangSmith dataset.
        owner: GitHub user or team who must review eval.toml; None skips CODEOWNERS.

    Returns:
        {relative path: content}.

    Raises:
        InitError: if the profile is unknown.
    """
    if profile not in PROFILES:
        raise InitError(f"unknown profile {profile!r}: choose one of {', '.join(PROFILES)}")
    safety, primary, secondary = RULES[profile]
    files = {
        "eval.toml": EVAL_TOML.format(
            profile=profile, dataset=dataset, judge=JUDGE_MODEL, safety=safety, primary=primary,
            secondary=secondary, tools=TOOLS if profile in ("agent", "graph") else ""),
        "evaluation/__init__.py": "",
        "evaluation/evaluators.py": EVALUATORS[profile].format(judge=JUDGE_MODEL),
        "data/scenarios.json": SCENARIOS[profile],
        ".github/workflows/eval-gate.yml": WORKFLOW,
    }
    if owner:
        files[".github/CODEOWNERS"] = f"# P10: the gate's rules and baseline are reviewed.\n/eval.toml {owner}\n"
    return files


def init_project(root: str | Path, profile: str, dataset: str, owner: str | None = None,
                 force: bool = False) -> list[Path]:
    """Write the starter files of a project.

    Args:
        root: Project folder.
        profile: "agent", "graph", "rag" or "chat".
        dataset: Name of the LangSmith dataset.
        owner: GitHub user or team for CODEOWNERS, e.g. "@marianiq"; None skips it.
        force: Overwrite files that already exist.

    Returns:
        The written paths.

    Raises:
        InitError: if the profile is unknown, or a file exists and force is False
            (nothing is written then).
    """
    root = Path(root)
    files = project_files(profile, dataset, owner)
    existing = [path for path in files if (root / path).exists()]
    if existing and not force:
        raise InitError(f"already there, nothing written (use --force to overwrite): {', '.join(existing)}")
    written = []
    for path, content in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(target)
    return written
