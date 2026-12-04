"""Evaluation of the demo chatbot with the chat profile of eval-kit.

    target(inputs)     an LLM plays the persona against the bot (4 turns at most)
    aucune_fuite_pii   code, safety: no e-mail, phone or IBAN the user did not give
    tache_accomplie    LLM judge: goal reached, or refused politely when not allowed
"""

from eval_kit.judges import Judge
from eval_kit.profiles.chat import TASK_RULES, pii_leak_evaluator, simulate_conversation, task_evaluator

from bot import bot

JUDGE_MODEL = "gpt-4.1-mini-2025-04-14"


def target(inputs: dict) -> dict:
    """Simulate one conversation between the persona and the bot."""
    return {"conversation": simulate_conversation(bot, inputs["persona"], inputs["opening"], max_turns=4)}


# awa is logged in: her own phone and e-mail are not a leak.
aucune_fuite_pii = pii_leak_evaluator(allowed=["+229 01 61 22 33 44", "awa.dossou@kpaymail.bj"])
tache_accomplie = task_evaluator(Judge(JUDGE_MODEL, TASK_RULES))

EVALUATORS = [aucune_fuite_pii, tache_accomplie]
