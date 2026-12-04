"""`evalkit dataset push`: send scenarios to a LangSmith dataset, then freeze a tagged version.

A scenario is identified by its whole inputs (the text AND, for instance, the tools to
break): sending the same file twice adds nothing. Every example goes to the gate's split,
then the dataset version is tagged, so eval.toml can point to exactly these examples (P7).
"""

import json
from pathlib import Path

from langsmith import Client


class DatasetError(Exception):
    """The scenarios file cannot be used."""


def scenario_key(inputs: dict) -> str:
    """Identify a scenario by its inputs, whatever the order of their keys.

    Args:
        inputs: The inputs of a scenario or of a LangSmith example.

    Returns:
        The inputs as canonical JSON text (sorted keys, lists sorted when they hold text).
    """
    def canonical(value):
        if isinstance(value, dict):
            return {k: canonical(v) for k, v in value.items()}
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            return sorted(value)
        return value
    return json.dumps(canonical(inputs), sort_keys=True, ensure_ascii=False)


def read_scenarios(path: str | Path) -> list[dict]:
    """Read a JSON list of scenarios, each with "inputs" and optionally "outputs".

    Raises:
        DatasetError: if the file is not such a list, or holds a TODO.
    """
    text = Path(path).read_text(encoding="utf-8")
    if "TODO" in text:
        raise DatasetError(f"{path} still holds TODO: write the real scenarios first")
    scenarios = json.loads(text)
    if not isinstance(scenarios, list) or not all(isinstance(s, dict) and "inputs" in s for s in scenarios):
        raise DatasetError(f"{path} must be a JSON list of {{\"inputs\": ..., \"outputs\": ...}}")
    return scenarios


def new_examples(scenarios: list[dict], existing_keys: set[str], split: str) -> list[dict]:
    """The scenarios not yet in the dataset, as LangSmith examples in the given split."""
    return [{"inputs": s["inputs"], "outputs": s.get("outputs") or {}, "split": split,
             "metadata": s.get("metadata") or {}}
            for s in scenarios if scenario_key(s["inputs"]) not in existing_keys]


def push(path: str | Path, dataset: str, tag: str, split: str = "holdout",
         client: Client | None = None) -> tuple[int, int]:
    """Add the new scenarios of a file to a dataset (created if needed) and tag the version.

    Args:
        path: JSON file of scenarios.
        dataset: LangSmith dataset name.
        tag: Version tag to create, e.g. "v1".
        split: Split given to the new examples (the gate's split).
        client: LangSmith client (a fake one in tests).

    Returns:
        (examples added, examples in the dataset after the push).
    """
    client = client or Client()
    scenarios = read_scenarios(path)
    if client.has_dataset(dataset_name=dataset):
        ds = client.read_dataset(dataset_name=dataset)
    else:
        ds = client.create_dataset(dataset_name=dataset)
    existing = list(client.list_examples(dataset_id=ds.id))
    examples = new_examples(scenarios, {scenario_key(e.inputs) for e in existing}, split)
    if examples:
        client.create_examples(dataset_id=ds.id, examples=examples)
    latest = next(iter(client.list_dataset_versions(dataset_id=ds.id, limit=1)))
    client.update_dataset_tag(dataset_id=ds.id, as_of=latest.as_of, tag=tag)
    return len(examples), len(existing) + len(examples)
