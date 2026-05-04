import fitz  # PyMuPDF
from dataclasses import dataclass


@dataclass
class PageChunk:
    page_number: int
    text: str


def extract_text_by_page(pdf_bytes: bytes) -> list[PageChunk]:
    """
    Extracts text from a PDF, page by page.
    Returns a list of PageChunk objects with page numbers (1-indexed).
    """
    chunks = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text").strip()
        if text:  # skip blank pages
            chunks.append(PageChunk(page_number=page_num + 1, text=text))

    doc.close()
    return chunks


def build_annotated_text(chunks: list[PageChunk]) -> str:
    """
    Merges all pages into a single string with page markers.
    This lets the LLM reference page numbers in its output.
    Example output:
        [PAGE 1]
        This agreement is entered into...
        [PAGE 2]
        Section 3. Confidentiality...
    """
    parts = []
    for chunk in chunks:
        parts.append(f"[PAGE {chunk.page_number}]\n{chunk.text}")
    return "\n\n".join(parts)


def get_document_stats(chunks: list[PageChunk]) -> dict:
    """Returns basic stats about the extracted document."""
    total_chars = sum(len(c.text) for c in chunks)
    total_words = sum(len(c.text.split()) for c in chunks)
    return {
        "pages": len(chunks),
        "words": total_words,
        "characters": total_chars,
        "estimated_tokens": total_chars // 4,  # rough approximation
    }