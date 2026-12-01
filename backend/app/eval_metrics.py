from collections.abc import Sequence


def evaluate_rankings(
    questions: Sequence[dict],
    rankings: Sequence[Sequence[tuple[str, float]]],
    min_similarity: float,
    citation_sources: Sequence[str | None] | None = None,
) -> dict:
    if len(questions) != len(rankings):
        raise ValueError("Each benchmark question must have exactly one retrieval ranking.")
    if citation_sources is not None and len(questions) != len(citation_sources):
        raise ValueError("Each benchmark question must have exactly one selected citation source.")

    in_scope = [
        (question, ranking)
        for question, ranking in zip(questions, rankings, strict=True)
        if not question["out_of_scope"]
    ]
    out_of_scope = [
        (question, ranking)
        for question, ranking in zip(questions, rankings, strict=True)
        if question["out_of_scope"]
    ]
    top_five_hits = sum(
        bool(set(question["expected_sources"]) & {name for name, _ in ranking[:5]})
        for question, ranking in in_scope
    )
    citation_hits = sum(
        (citation_sources[index] in question["expected_sources"])
        if citation_sources is not None
        else bool(ranking and ranking[0][0] in question["expected_sources"])
        for index, (question, ranking) in enumerate(zip(questions, rankings, strict=True))
        if not question["out_of_scope"]
    )
    correct_refusals = sum(
        not ranking or ranking[0][1] < min_similarity
        for _, ranking in out_of_scope
    )
    return {
        "in_scope_questions": len(in_scope),
        "top_five_source_recall": top_five_hits / len(in_scope) if in_scope else None,
        "top_source_citation_accuracy": citation_hits / len(in_scope) if in_scope else None,
        "out_of_scope_questions": len(out_of_scope),
        "out_of_scope_refusal_accuracy": (
            correct_refusals / len(out_of_scope) if out_of_scope else None
        ),
    }
