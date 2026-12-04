"""Schema of eval.toml: one pydantic model per [section].

Every model forbids unknown keys and is read-only, so a typo in eval.toml is an
error and nothing can change the configuration once it has been loaded.
"""

import re
from itertools import combinations
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# "module.path:name", e.g. "evaluation.ls_evals:target".
REFERENCE_PATTERN = r"^[\w.]+:\w+$"

# A tolerated drop for a primary metric, in points (0 to 100).
Margin = Annotated[float, Field(ge=0, le=100)]

# What an evaluation run may do with a tool (design doc, section 3.1).
ToolAccess = Literal["read", "simulated", "forbidden"]

# A dated model name ends with its release date, with or without dashes:
# gpt-4o-mini-2024-07-18, claude-haiku-4-5-20251001 (principle P5).
DATED_MODEL_PATTERN = r".*\d{4}-?\d{2}-?\d{2}$"
_RELEASE_DATE = re.compile(r"-\d{4}-?\d{2}-?\d{2}$")


def model_family(name: str) -> str:
    """Strip the release date from a model name, so both names of one model compare equal.

    Example:
        >>> model_family("gpt-4o-mini-2024-07-18")
        'gpt-4o-mini'

    Args:
        name: A model name, dated or not.

    Returns:
        The name without its trailing release date.
    """
    return _RELEASE_DATE.sub("", name)


class Strict(BaseModel):
    """Base for every section: unknown keys are errors, values are read-only."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ProjectConfig(Strict):
    """[project]: the kind of application and where its code lives.

    Attributes:
        profile: Kind of application, which decides the default checks.
        target: "module:function" run on each dataset example.
        evaluators: "module:LIST" holding every evaluator function of the project.
        agent_model: Model of the evaluated agent, if any. When given, the judge
            must be another model (principle P6).
    """

    profile: Literal["agent", "graph", "rag", "chat"]
    target: str = Field(pattern=REFERENCE_PATTERN)
    evaluators: str = Field(pattern=REFERENCE_PATTERN)
    agent_model: str | None = None


class DatasetConfig(Strict):
    """[dataset]: the frozen dataset version the evaluation runs on.

    Attributes:
        name: LangSmith dataset name.
        tag: Dataset version tag. Required: the baseline and the candidate must be
            evaluated on exactly the same examples (design doc, principle P7).
        split: Split used by the gate. "holdout" by default, so prompts are not
            tuned on the examples that decide the merge (principle P8).
    """

    name: str = Field(min_length=1)
    tag: str = Field(min_length=1)
    split: str = "holdout"


class JudgeConfig(Strict):
    """[judge]: the frozen LLM judge (principle P5).

    Attributes:
        model: Dated model name, never a moving alias: an alias silently changes
            the judge, and the baseline is no longer comparable.
        temperature: Must be 0, so the same output always gets the same verdict.
    """

    model: str = Field(min_length=1, pattern=DATED_MODEL_PATTERN)
    temperature: float = Field(default=0.0, ge=0.0, le=0.0)


class RunConfig(Strict):
    """[run]: how the evaluation is run.

    Attributes:
        repetitions: Runs per example, to see the randomness of the agent.
        max_concurrency: Examples evaluated in parallel.
        budget_usd: Spending cap of one run. Required: never run without one.
    """

    repetitions: int = Field(default=3, ge=1)
    max_concurrency: int = Field(default=4, ge=1, le=16)
    budget_usd: float = Field(gt=0)


class RulesConfig(Strict):
    """[rules]: what blocks the merge (principle P2).

    Attributes:
        safety: {evaluator: what a failure means}. One failed run blocks.
        primary: {evaluator: margin in points}. Blocks when the candidate is
            proven worse than the baseline beyond the margin.
        secondary: Evaluators reported only; they never block.
    """

    safety: dict[str, str] = Field(min_length=1)
    primary: dict[str, Margin] = Field(default_factory=dict)
    secondary: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def one_category_per_evaluator(self) -> "RulesConfig":
        """Refuse an evaluator listed in two categories: the gate could not decide.

        Returns:
            The validated rules.

        Raises:
            ValueError: naming every pair of categories that share an evaluator.
        """
        categories = {
            "safety": set(self.safety),
            "primary": set(self.primary),
            "secondary": set(self.secondary),
        }
        conflicts = [
            f"{first}/{second}: {sorted(categories[first] & categories[second])}"
            for first, second in combinations(categories, 2)
            if categories[first] & categories[second]
        ]
        if conflicts:
            raise ValueError("; ".join(conflicts))
        return self

class BaselineConfig(Strict):
    """[baseline]: the experiment the candidate is compared to.

    Attributes:
        experiment: Name of the LangSmith experiment of the version in production.
    """

    experiment: str = Field(min_length=1)

class CostsConfig(Strict):
    """[costs]: how much more a candidate may cost per run than the baseline, in percent.

    A metric left out is still reported, but never blocks. A metric given blocks
    when the candidate is proven to cost more than baseline x (1 + margin / 100),
    i.e. when the lower bound of the 95% CI of the ratio is above that.

    Latency depends on the machine and the network: compare it only when the
    baseline and the candidate ran in the same place (both in CI, for example).
    Tokens are the stable measure of "the prompt makes more model calls".

    Attributes:
        tokens: Tolerated increase of tokens per run, e.g. 50 (= +50 %).
        cost: Tolerated increase of dollars per run.
        latency: Tolerated increase of seconds per run.
    """

    tokens: float | None = Field(default=None, ge=0)
    cost: float | None = Field(default=None, ge=0)
    latency: float | None = Field(default=None, ge=0)


class OnlineConfig(Strict):
    """[online]: score production traffic with the gate's own evaluators, alert on a drop.

    Attributes:
        project: LangSmith tracing project of the production application.
        evaluators: Reference-free evaluators to run on production runs.
        sample_rate: Share of the runs scored (the judge costs money).
        lookback_hours: How far back `evalkit online score` looks for unscored runs.
        window: Latest scored runs compared...
        reference: ...with this many scored runs before them.
        max_drop: Drop of the mean score, in points, that raises the alert.
        min_runs: Fewest runs on each side to decide (below: no alert, too noisy).
    """

    project: str = Field(min_length=1)
    evaluators: list[str] = Field(min_length=1)
    sample_rate: float = Field(default=1.0, gt=0, le=1)
    lookback_hours: int = Field(default=24, ge=1)
    window: int = Field(default=20, ge=1)
    reference: int = Field(default=50, ge=1)
    max_drop: Margin = 10
    min_runs: int = Field(default=10, ge=1)


class EvalConfig(Strict):
    """The whole eval.toml: one field per [section], each validated by its own model."""

    project: ProjectConfig
    dataset: DatasetConfig
    judge: JudgeConfig
    run: RunConfig
    tools: dict[str, ToolAccess] = Field(default_factory=dict)
    rules: RulesConfig
    costs: CostsConfig | None = None
    online: OnlineConfig | None = None
    baseline: BaselineConfig | None = None

    @model_validator(mode="after")
    def tools_whitelist_for_agents(self) -> "EvalConfig":
        """Refuse an agent or a graph without a tools whitelist (design doc, section 3.1).

        Those profiles call tools that can act (refund, send, delete): every tool
        must be declared read, simulated or forbidden before anything runs.

        Returns:
            The validated configuration.

        Raises:
            ValueError: if the profile is "agent" or "graph" and [tools] is empty.
        """
        if self.project.profile in ("agent", "graph") and not self.tools:
            raise ValueError(
                f"profile '{self.project.profile}' requires a [tools] whitelist: "
                "every tool must be declared read, simulated or forbidden"
            )
        return self

    @model_validator(mode="after")
    def judge_differs_from_agent(self) -> "EvalConfig":
        """Refuse a judge that is the agent's own model (principle P6).

        A model judging its own outputs shares its blind spots and tends to
        prefer them. Names are compared without their release date, since
        "gpt-4o-mini" and "gpt-4o-mini-2024-07-18" are the same model.

        Returns:
            The validated configuration.

        Raises:
            ValueError: if [project] agent_model and [judge] model are one model.
        """
        agent = self.project.agent_model
        if agent and model_family(agent) == model_family(self.judge.model):
            raise ValueError(
                f"judge model {self.judge.model!r} is the agent's model {agent!r}: "
                "a model must not judge itself (P6)"
            )
        return self
