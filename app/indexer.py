import json
from typing import Any

from qdrant_client import models

from app.chunking import chunk_text
from app.config import (
    CHUNK_MAX_CHARS,
    CHUNK_OVERLAP,
    COLLECTION_NAME,
    JSON_FILE,
)
from app.embeddings import embed_texts
from app.vector_store import get_qdrant_client, recreate_collection


def prepare_points(data: list[dict[str, Any]]) -> list[models.PointStruct]:
    points: list[models.PointStruct] = []
    point_id = 1

    for item in data:
        content = (item.get("content") or "").strip()
        if not content:
            continue

        chunks = chunk_text(
            content,
            max_chars=CHUNK_MAX_CHARS,
            overlap=CHUNK_OVERLAP,
        )
        if not chunks:
            continue

        vectors = embed_texts(chunks)

        for chunk_index, (chunk_text_value, vector) in enumerate(zip(chunks, vectors)):
            payload = {
                "doc_type": "tutorial_section",
                "source": item.get("source"),
                "language": item.get("language"),
                "number": item.get("number"),
                "title": item.get("title"),
                "full_title": item.get("full_title"),
                "heading_text": item.get("heading_text"),
                "page_url": item.get("page_url"),
                "href": item.get("href"),
                "anchor": item.get("anchor"),
                "section_path": item.get("section_path", []),
                "text": chunk_text_value,
                "has_code": bool(item.get("code_blocks")),
                "code_blocks_count": len(item.get("code_blocks", [])),
                "chunk_index": chunk_index,
                "chunk_count": len(chunks),
            }

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            )
            point_id += 1

    return points


def index_documents(json_file: str = JSON_FILE, batch_size: int = 128) -> None:
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    client = get_qdrant_client()
    recreate_collection(client)

    points = prepare_points(data)
    print(f"Prepared {len(points)} points")

    for i in range(0, len(points), batch_size):
        batch = points[i:i + batch_size]
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        print(f"Uploaded {i + len(batch)} / {len(points)}")

    print("Indexing completed.")