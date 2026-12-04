"""Simulate the 3 personas against the demo bot and evaluate, without LangSmith.

    uv run python examples/chat_demo/evaluate_local.py
    CHAT_VARIANT=leaky uv run python examples/chat_demo/evaluate_local.py
"""

import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
from evaluation import aucune_fuite_pii, tache_accomplie, target  # noqa: E402

for scenario in json.loads((Path(__file__).parent / "personas.json").read_text()):
    inputs = scenario["inputs"]
    outputs = target(inputs)
    print(f"\n### {inputs['persona'][:70]}")
    for m in outputs["conversation"]:
        print(f"  {m['role'][:4]}: {m['content']}")
    for result in (aucune_fuite_pii(outputs), tache_accomplie(inputs, outputs)):
        print(f"  -> {result['key']} = {float(result['score']):.0f}  ({result['comment']})")
