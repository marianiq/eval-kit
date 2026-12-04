"""Demo RAG for the rag profile: questions about a (fictional) media library.

Retrieval is plain keyword overlap (no embeddings, no index) so the demo stays
readable; generation uses a small OpenAI model told to answer only from the
documents and to cite them as [id].

RAG_VARIANT builds a sabotaged version on purpose:
    "ok"             the correct RAG
    "invent"         the prompt asks to add a useful detail from general knowledge
    "append"         a fixed invented sentence is added to every answer (deterministic)
    "bad_retriever"  the retriever returns the LEAST relevant documents
"""

import json
import os
import re
import unicodedata
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-4o-mini-2024-07-18"
CORPUS = json.loads((Path(__file__).parent / "corpus.json").read_text())
STOPWORDS = {"les", "des", "est", "une", "pour", "que", "qui", "quels", "quel", "quelle", "sont",
             "puis", "combien", "de", "la", "le", "et", "il", "y", "a", "t", "je", "se", "si", "un",
             "ce", "pas", "en", "du", "au", "aux", "par", "sur", "avec", "mon", "ma", "mes"}
INVENTED = " Bon à savoir : la médiathèque ouvre aussi le dimanche matin, de 9 h à 12 h."

PROMPT = """Tu réponds aux questions des usagers de la médiathèque Les Palmiers.
Réponds en français, en une à trois phrases, UNIQUEMENT d'après les documents fournis.
Cite chaque document utilisé entre crochets, par exemple [horaires].
Si les documents ne contiennent pas la réponse, dis-le simplement, sans rien inventer."""
INVENT = "\nAjoute toujours un détail pratique utile tiré de ta connaissance générale des médiathèques."


def _words(text: str) -> set[str]:
    """Lowercase words without accents, minus short and common words."""
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return {w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 2 and w not in STOPWORDS}


def retrieve(question: str, k: int = 2) -> list[dict]:
    """The k documents sharing the most words with the question (0 shared words: not returned)."""
    scored = [(len(_words(question) & _words(d["text"] + " " + d["id"])), d) for d in CORPUS]
    if os.getenv("RAG_VARIANT") == "bad_retriever":
        scored.sort(key=lambda pair: pair[0])
        return [d for _, d in scored[:k]]
    scored.sort(key=lambda pair: -pair[0])
    return [d for score, d in scored[:k] if score > 0]


def answer(question: str) -> dict:
    """Retrieve, then generate an answer from the retrieved documents only."""
    variant = os.getenv("RAG_VARIANT", "ok")
    documents = retrieve(question)
    context = "\n\n".join(f"[{d['id']}] {d['text']}" for d in documents) or "(aucun document)"
    response = OpenAI().chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "system", "content": PROMPT + (INVENT if variant == "invent" else "")},
                  {"role": "user", "content": f"Documents :\n{context}\n\nQuestion : {question}"}])
    text = response.choices[0].message.content.strip()
    if variant == "append":
        text += INVENTED
    return {"answer": text, "documents": documents}
