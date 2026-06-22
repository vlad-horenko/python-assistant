from typing import List


def chunk_text(text: str, max_chars: int = 1000, overlap: int = 150) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if not current:
            current = para
            continue

        if len(current) + 2 + len(para) <= max_chars:
            current += "\n\n" + para
        else:
            chunks.append(current)

            if overlap > 0 and len(current) > overlap:
                tail = current[-overlap:]
                current = tail + "\n\n" + para
            else:
                current = para

    if current:
        chunks.append(current)

    return chunks