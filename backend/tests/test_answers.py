from datetime import date

from app.answers import ABSTENTION, Evidence, build_answer


def item(name: str, day: int, content: str, similarity: float) -> Evidence:
    return Evidence(name, date(2026, 1, day), 2, content, similarity)


def test_abstains_when_no_evidence_meets_threshold():
    answer = build_answer("When is the exam?", [item("notice.pdf", 1, "Exam soon.", 0.1)])

    assert answer.text == ABSTENTION
    assert answer.citations == []


def test_prefers_newest_relevant_source_and_reports_precedence():
    answer = build_answer(
        "When is the exam?",
        [
            item("old.pdf", 1, "Exam on Monday.", 0.9),
            item("new.pdf", 20, "Exam moved to Friday.", 0.7),
        ],
    )

    assert answer.text == "Exam moved to Friday."
    assert [citation.document_name for citation in answer.citations] == ["new.pdf"]
    assert answer.newer_source_preferred
