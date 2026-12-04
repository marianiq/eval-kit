"""Evaluation of the demo RAG with the rag profile of eval-kit.

    rappel_documents   code: did the retriever return the expected documents?
    citations_valides  code: does the answer cite only retrieved documents?
    ancrage            LLM judge: is every claim of the answer in the documents?

The judge model is dated (P5) and is not the RAG's model (P6). It is not calibrated
on human labels yet: in eval.toml it must stay secondary until it is (P4).
"""

from eval_kit.judges import Judge
from eval_kit.profiles.rag import (
    GROUNDEDNESS_RULES,
    citations_valid,
    grounded_evaluator,
    retrieval_recall,
)

from app import answer

JUDGE_MODEL = "gpt-4.1-mini-2025-04-14"
GROUNDED = Judge(JUDGE_MODEL, GROUNDEDNESS_RULES)


def target(inputs: dict) -> dict:
    """Answer one question: the answer and the documents it was built from."""
    return answer(inputs["question"])


ancrage = grounded_evaluator(GROUNDED)


def rappel_documents(outputs: dict, reference_outputs: dict) -> dict:
    """Code: share of the expected documents that were retrieved."""
    return retrieval_recall(outputs, reference_outputs)


def citations_valides(outputs: dict) -> dict:
    """Code: no citation of a document that was not retrieved."""
    return citations_valid(outputs)


EVALUATORS = [rappel_documents, citations_valides, ancrage]
