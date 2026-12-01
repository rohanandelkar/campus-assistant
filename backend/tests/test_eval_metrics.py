from app.eval_metrics import evaluate_rankings


def test_evaluation_measures_retrieval_citations_and_abstention():
    questions = [
        {"expected_sources": ["new.pdf"], "out_of_scope": False},
        {"expected_sources": [], "out_of_scope": True},
    ]
    rankings = [[("old.pdf", 0.8), ("new.pdf", 0.7)], [("irrelevant.pdf", 0.1)]]

    metrics = evaluate_rankings(
        questions,
        rankings,
        min_similarity=0.3,
        citation_sources=["new.pdf", None],
    )

    assert metrics == {
        "in_scope_questions": 1,
        "top_five_source_recall": 1.0,
        "top_source_citation_accuracy": 1.0,
        "out_of_scope_questions": 1,
        "out_of_scope_refusal_accuracy": 1.0,
    }
