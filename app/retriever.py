from typing import Any

from qdrant_client import models

from app.config import COLLECTION_NAME, DEFAULT_SOURCE, SCORE_THRESHOLD, TOP_K
from app.embeddings import embed_text
from app.vector_store import get_qdrant_client


def retrieve_contexts(
    query: str,
    top_k: int = TOP_K,
    language: str | None = None,
    source: str | None = DEFAULT_SOURCE,
) -> list[dict[str, Any]]:
    client = get_qdrant_client()
    query_vector = embed_text(query)

    must_conditions = []

    if source:
        must_conditions.append(
            models.FieldCondition(
                key="source",
                match=models.MatchValue(value=source),
            )
        )

    if language:
        must_conditions.append(
            models.FieldCondition(
                key="language",
                match=models.MatchValue(value=language),
            )
        )

    query_filter = models.Filter(must=must_conditions) if must_conditions else None

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        query_filter=query_filter,
        with_payload=True,
        with_vectors=False,
        score_threshold=SCORE_THRESHOLD,
    )

    contexts = []
    for point in results.points:
        payload = point.payload or {}
        contexts.append({
            "score": float(point.score),
            "number": payload.get("number"),
            "title": payload.get("title"),
            "heading_text": payload.get("heading_text"),
            "page_url": payload.get("page_url"),
            "anchor": payload.get("anchor"),
            "text": payload.get("text", ""),
            "language": payload.get("language"),
            "has_code": payload.get("has_code"),
        })

    return contexts