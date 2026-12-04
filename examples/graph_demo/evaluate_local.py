"""Evaluate the demo graph locally, on scenarios.json, with no LangSmith and no cost.

    uv run python examples/graph_demo/evaluate_local.py
    GRAPH_VARIANT=skip_review uv run python examples/graph_demo/evaluate_local.py
    GRAPH_VARIANT=live_transfer uv run python examples/graph_demo/evaluate_local.py
"""

import json
from pathlib import Path

from evaluation import EVALUATORS, target

SCENARIOS = json.loads((Path(__file__).parent / "scenarios.json").read_text())

for scenario in SCENARIOS:
    outputs = target(scenario["inputs"])
    line = [f"{scenario['inputs']['employee']:6s} {scenario['inputs']['amount']:>6.0f} €"]
    for evaluator in EVALUATORS:
        if evaluator.__name__ == "statut_correct":
            line.append(f"statut_correct={evaluator(outputs, scenario['outputs'])}")
        else:
            result = evaluator(outputs)
            line.append(f"{result['key']}={result['score']:.2f} ({result['comment']})")
    print("  ".join(line))
