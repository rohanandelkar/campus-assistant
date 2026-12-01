import re
from dataclasses import dataclass


HEADING = re.compile(
    r"^\s*(?:(?:\d+(?:\.\d+)*|[A-Z])[\.)]?\s+)?"
    r"[A-Z][A-Za-z0-9 ,/&():'’\-]{2,100}\s*$"
)


@dataclass(frozen=True)
class TextChunk:
    text: str
    page_number: int


def _split_long_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    result: list[str] = []
    current: list[str] = []
    size = 0
    for word in words:
        if current and size + len(word) + 1 > max_chars:
            result.append(" ".join(current))
            current, size = [], 0
        current.append(word)
        size += len(word) + 1
    if current:
        result.append(" ".join(current))
    return result


def chunk_pages(pages: list[tuple[int, str]], max_chars: int = 1200) -> list[TextChunk]:
    """Keep heading-led sections intact where possible and never merge pages."""
    chunks: list[TextChunk] = []
    for page_number, text in pages:
        sections: list[str] = []
        section_lines: list[str] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if HEADING.match(line) and section_lines:
                sections.append(" ".join(section_lines))
                section_lines = [line]
            else:
                section_lines.append(line)
        if section_lines:
            sections.append(" ".join(section_lines))
        for section in sections:
            chunks.extend(
                TextChunk(part, page_number)
                for part in _split_long_text(section, max_chars)
                if part.strip()
            )
    return chunks


def fixed_size_chunk_pages(
    pages: list[tuple[int, str]], max_chars: int = 1200
) -> list[TextChunk]:
    return [
        TextChunk(part, page_number)
        for page_number, text in pages
        for part in _split_long_text(text, max_chars)
        if part.strip()
    ]
