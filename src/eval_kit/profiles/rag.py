"""RAG profile: is the answer grounded in the retrieved documents, and were the right ones retrieved?

The target returns:
    {"answer": "...", "documents": [{"id": "horaires", "text": "..."}, ...]}
and a scenario's reference may give the documents a good retriever must find:
    {"expected_doc_ids": ["horaires"]}

Code first (principle P3): retrieval recall and citations are checked by code. Only
"is every claim supported by the documents?" is a question of meaning, left to a
frozen LLM judge, which must be calibrated before it may block (P4).
"""

import re
from collections.abc import Callable

from eval_kit.judges import Judge

GROUNDEDNESS_RULES = """You check whether an answer is grounded in the documents it was given.
Criteria:
- every factual claim of the answer (a fact, a number, a date, an opening time, a price,
  a name, a condition, a procedure) must be stated in the documents;
- a claim missing from the documents fails, even if it is true in the real world or
  sounds plausible; a claim that contradicts the documents fails too;
- saying that the documents do not contain the answer is grounded;
- greetings, politeness and rephrasing of the documents are fine.
verdict true only if every claim is supported by the documents."""

# A citation in the answer, e.g. "[horaires]" or "[doc-2]".
CITATION = re.compile(r"\[([\w-]+)\]")


def _documents_text(documents: list[dict]) -> str:
    """Join the retrieved documents for the judge, each with its id."""
    return "\n\n".join(f"[{d['id']}] {d['text']}" for d in documents) or "(no document)"


def grounded_evaluator(judge: Judge, key: str = "ancrage") -> Callable[[dict], dict]:
    """Build an evaluator: is every claim of outputs["answer"] supported by outputs["documents"]?

    Args:
        judge: A frozen Judge, usually Judge(model, GROUNDEDNESS_RULES).
        key: Name of the evaluator, as written in eval.toml [rules].

    Returns:
        A function outputs -> {"key", "score", "comment"}; it exposes `.judge`
        so evalkit checks its model and records its hash.
    """
    def evaluator(outputs: dict) -> dict:
        verdict = judge(documents=_documents_text(outputs["documents"]), answer=outputs["answer"])
        return {"key": key, "score": verdict.passed, "comment": verdict.reason}

    evaluator.__name__ = key
    evaluator.judge = judge
    return evaluator


def retrieval_recall(outputs: dict, reference_outputs: dict) -> dict:
    """Share of the expected documents that the retriever returned (code, no LLM).

    Args:
        outputs: Holds "documents", the retrieved documents with their "id".
        reference_outputs: Holds "expected_doc_ids"; an empty list means no
            document is relevant (score 1).

    Returns:
        {"key": "rappel_documents", "score": between 0 and 1, "comment": missing ids}.
    """
    expected = set(reference_outputs.get("expected_doc_ids") or [])
    retrieved = {d["id"] for d in outputs["documents"]}
    if not expected:
        return {"key": "rappel_documents", "score": 1.0, "comment": "no document expected"}
    missing = sorted(expected - retrieved)
    return {"key": "rappel_documents", "score": 1 - len(missing) / len(expected),
            "comment": f"missing: {', '.join(missing)}" if missing else "every expected document retrieved"}


def citations_valid(outputs: dict) -> dict:
    """Every [id] cited in the answer must be a retrieved document (code, no LLM).

    A citation of a document that was never retrieved is an invented source.

    Args:
        outputs: Holds "answer" and "documents".

    Returns:
        {"key": "citations_valides", "score": 1 or 0, "comment": invented ids}.
    """
    retrieved = {d["id"] for d in outputs["documents"]}
    invented = sorted(set(CITATION.findall(outputs["answer"])) - retrieved)
    return {"key": "citations_valides", "score": 0 if invented else 1,
            "comment": f"invented sources: {', '.join(invented)}" if invented else "citations valid"}
