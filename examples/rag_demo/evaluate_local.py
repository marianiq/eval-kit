"""Evaluate the demo RAG locally on scenarios.json, without LangSmith (a few model calls).

    uv run python examples/rag_demo/evaluate_local.py
    RAG_VARIANT=append uv run python examples/rag_demo/evaluate_local.py
    RAG_VARIANT=invent uv run python examples/rag_demo/evaluate_local.py
    RAG_VARIANT=bad_retriever uv run python examples/rag_demo/evaluate_local.py
"""

import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
from evaluation import ancrage, citations_valides, rappel_documents, target  # noqa: E402

SCENARIOS = json.loads((Path(__file__).parent / "scenarios.json").read_text())

totals = {"rappel_documents": 0.0, "citations_valides": 0.0, "ancrage": 0.0}
for scenario in SCENARIOS:
    outputs = target(scenario["inputs"])
    results = [rappel_documents(outputs, scenario["outputs"]), citations_valides(outputs), ancrage(outputs)]
    print(f"\n? {scenario['inputs']['question']}\n> {outputs['answer']}")
    for r in results:
        totals[r["key"]] += float(r["score"])
        print(f"   {r['key']:18s} {float(r['score']):.2f}  {r['comment']}")
print("\n" + "  ".join(f"{k}={v / len(SCENARIOS):.2f}" for k, v in totals.items()))
