"""Ready-made evaluators per kind of application (design doc, section 6).

    graph   paths through a LangGraph graph: transitions between nodes, interrupts,
            forbidden nodes, safety gates, loops
    rag     answers grounded in the retrieved documents, retrieval recall
    chat    simulated conversations with personas, personal data leaks

Each factory returns a plain evaluator function (outputs -> {"key", "score",
"comment"}), usable by client.evaluate in CI and on production traces alike.
"""
