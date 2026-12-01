from app.chunking import chunk_pages


def test_heading_aware_chunks_keep_page_metadata_and_split_long_sections():
    result = chunk_pages(
        [(1, "Exam schedule\nThe examination begins on the first Monday of May.\n\nScholarship\nApplications close soon.")],
        max_chars=48,
    )

    assert len(result) == 3
    assert all(chunk.page_number == 1 for chunk in result)
    assert "Exam schedule" in result[0].text
    assert "Scholarship" in result[-1].text
