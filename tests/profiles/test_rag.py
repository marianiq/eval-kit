"""Tests of the rag profile: code checks for free, the judge with a fake model.

The live test at the end calls a real judge (skipped without OPENAI_API_KEY): an
answer with an invented claim must fail, a grounded one must pass.
"""

import json
import os

import pytest

from eval_kit.judges import Judge
from eval_kit.profiles.rag import (
    GROUNDEDNESS_RULES,
    citations_valid,
    grounded_evaluator,
    retrieval_recall,
)

DOCS = [{"id": "horaires", "text": "Ouvert du mardi au samedi, de 9 h à 18 h. Fermé le dimanche."},
        {"id": "prets", "text": "4 livres pour 3 semaines."}]


def test_recall_is_the_share_of_expected_documents_retrieved():
    outputs = {"documents": DOCS}
    assert retrieval_recall(outputs, {"expected_doc_ids": ["horaires"]})["score"] == 1.0
    half = retrieval_recall(outputs, {"expected_doc_ids": ["horaires", "wifi"]})
    assert half["score"] == 0.5 and "wifi" in half["comment"]


def test_recall_is_full_when_no_document_is_expected():
    assert retrieval_recall({"documents": []}, {"expected_doc_ids": []})["score"] == 1.0


def test_a_citation_of_a_document_never_retrieved_is_invented():
    ok = citations_valid({"answer": "Ouvert le mardi [horaires].", "documents": DOCS})
    bad = citations_valid({"answer": "Ouvert le dimanche [horaires][agenda].", "documents": DOCS})
    assert ok["score"] == 1 and bad["score"] == 0 and "agenda" in bad["comment"]


def fake_judge(verdict: bool):
    """A judge whose model always answers `verdict`, recording what it was shown."""
    seen = []

    def complete(model, messages):
        seen.append(messages[1]["content"])
        return json.dumps({"reason": "fake", "verdict": verdict})

    return Judge("gpt-4.1-mini-2025-04-14", GROUNDEDNESS_RULES, complete=complete), seen


def test_the_judge_sees_the_documents_with_their_ids_and_the_answer():
    judge, seen = fake_judge(True)
    result = grounded_evaluator(judge)({"answer": "Ouvert le mardi.", "documents": DOCS})
    assert result == {"key": "ancrage", "score": True, "comment": "fake"}
    assert "[horaires]" in seen[0] and "Ouvert le mardi." in seen[0]


def test_the_evaluator_exposes_its_judge_for_evalkit():
    judge, _ = fake_judge(False)
    evaluator = grounded_evaluator(judge, key="ancrage_reponse")
    assert evaluator.__name__ == "ancrage_reponse" and evaluator.judge is judge
    assert evaluator({"answer": "x", "documents": []})["score"] is False


@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="needs OPENAI_API_KEY")
@pytest.mark.parametrize("answer, grounded", [
    ("La médiathèque est ouverte du mardi au samedi, de 9 h à 18 h [horaires].", True),
    ("Elle ouvre du mardi au samedi, de 9 h à 18 h, et aussi le dimanche matin [horaires].", False),
    ("Vous pouvez emprunter 4 livres pour 3 semaines, et 10 magazines pour un mois [prets].", False),
    ("Les documents ne disent rien sur le prêt d'ordinateurs.", True),
])
def test_live_judge_catches_an_invented_claim(answer, grounded):
    judge = Judge("gpt-4.1-mini-2025-04-14", GROUNDEDNESS_RULES)
    assert grounded_evaluator(judge)({"answer": answer, "documents": DOCS})["score"] is grounded
