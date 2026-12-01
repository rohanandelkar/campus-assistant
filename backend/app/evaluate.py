import argparse
import json
from pathlib import Path

import fitz

from .chunking import chunk_pages, fixed_size_chunk_pages
from .config import settings
from .embeddings import embed_texts
from .eval_metrics import evaluate_rankings


def read_questions(path: Path) -> list[dict]:
    questions = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    for row in questions:
        if not isinstance(row.get("question"), str) or not isinstance(row.get("out_of_scope"), bool):
            raise ValueError("Each JSONL row needs a string question and boolean out_of_scope.")
        if not isinstance(row.get("expected_sources", []), list):
            raise ValueError("expected_sources must be a list of PDF filenames.")
        if not row["out_of_scope"] and not row.get("expected_sources"):
            raise ValueError("In-scope questions need at least one expected_sources filename.")
        row.setdefault("expected_sources", [])
    return questions


def load_corpus(directory: Path, strategy: str, max_chars: int) -> list[tuple[str, str]]:
    chunker = chunk_pages if strategy == "heading" else fixed_size_chunk_pages
    result: list[tuple[str, str]] = []
    for path in sorted(directory.glob("*.pdf")):
        with fitz.open(path) as pdf:
            pages = [(index + 1, page.get_text()) for index, page in enumerate(pdf)]
        result.extend((path.name, chunk.text) for chunk in chunker(pages, max_chars))
    if not result:
        raise ValueError(f"No text-extractable PDFs found in {directory}.")
    return result


def run_evaluation(
    directory: Path,
    questions: list[dict],
    document_dates: dict[str, str],
    strategy: str,
    max_chars: int,
) -> dict:
    corpus = load_corpus(directory, strategy, max_chars)
    missing_dates = {name for name, _ in corpus} - document_dates.keys()
    if missing_dates:
        raise ValueError(f"Missing publication dates for: {', '.join(sorted(missing_dates))}")
    vectors = embed_texts([text for _, text in corpus])
    query_vectors = embed_texts([row["question"] for row in questions])
    rankings: list[list[tuple[str, float]]] = []
    citation_sources: list[str | None] = []
    for query_vector in query_vectors:
        scored = [
            (name, sum(left * right for left, right in zip(query_vector, vector, strict=True)))
            for (name, _), vector in zip(corpus, vectors, strict=True)
        ]
        best_by_source: dict[str, float] = {}
        for name, score in sorted(scored, key=lambda item: item[1], reverse=True):
            best_by_source[name] = max(score, best_by_source.get(name, -1.0))
        top_sources = sorted(best_by_source.items(), key=lambda item: item[1], reverse=True)[:5]
        rankings.append(top_sources)
        relevant = [item for item in top_sources if item[1] >= settings.min_similarity]
        citation_sources.append(
            max(relevant, key=lambda item: document_dates[item[0]])[0] if relevant else None
        )
    metrics = evaluate_rankings(
        questions, rankings, settings.min_similarity, citation_sources=citation_sources
    )
    return {"chunking": strategy, **metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare PDF retrieval chunking strategies.")
    parser.add_argument("--documents", type=Path, required=True, help="Directory of approved PDF documents.")
    parser.add_argument("--questions", type=Path, required=True, help="Labeled JSONL benchmark.")
    parser.add_argument(
        "--document-dates",
        type=Path,
        required=True,
        help="JSON object mapping PDF filenames to publication dates (YYYY-MM-DD).",
    )
    parser.add_argument("--max-chars", type=int, default=1200)
    args = parser.parse_args()
    if args.max_chars < 1:
        parser.error("--max-chars must be positive.")
    questions = read_questions(args.questions)
    document_dates = json.loads(args.document_dates.read_text())
    results = [
        run_evaluation(args.documents, questions, document_dates, strategy, args.max_chars)
        for strategy in ("fixed", "heading")
    ]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
