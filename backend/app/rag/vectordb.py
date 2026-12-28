from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from app.config import settings


def get_client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url)


def ensure_collection(client: QdrantClient, vector_size: int | None = None) -> None:
    size = vector_size or settings.embed_dim
    names = {c.name for c in client.get_collections().collections}
    if settings.qdrant_collection in names:
        return
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=qm.VectorParams(size=size, distance=qm.Distance.COSINE),
    )


def recreate_collection(client: QdrantClient, vector_size: int) -> None:
    names = {c.name for c in client.get_collections().collections}
    if settings.qdrant_collection in names:
        client.delete_collection(settings.qdrant_collection)
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=qm.VectorParams(size=vector_size, distance=qm.Distance.COSINE),
    )


def upsert_chunks(
    client: QdrantClient,
    texts: list[str],
    vectors: list[list[float]],
    source: str,
    *,
    recreate: bool = False,
) -> int:
    if len(texts) != len(vectors):
        raise ValueError("texts and vectors length mismatch")
    size = len(vectors[0]) if vectors else settings.embed_dim
    if recreate:
        recreate_collection(client, size)
    else:
        ensure_collection(client, vector_size=size)
    points = [
        qm.PointStruct(
            id=i,
            vector=vector,
            payload={"text": text, "source": source, "chunk_id": i},
        )
        for i, (text, vector) in enumerate(zip(texts, vectors, strict=True))
    ]
    client.upsert(collection_name=settings.qdrant_collection, points=points)
    return len(points)


def search(
    client: QdrantClient,
    query_vector: list[float],
    top_k: int | None = None,
) -> list[dict]:
    ensure_collection(client, vector_size=len(query_vector))
    limit = top_k or settings.top_k
    # qdrant-client récent : query_points ; ancien : search
    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=settings.qdrant_collection,
            query=query_vector,
            limit=limit,
            with_payload=True,
        )
        hits = response.points
    else:
        hits = client.search(
            collection_name=settings.qdrant_collection,
            query_vector=query_vector,
            limit=limit,
            with_payload=True,
        )
    results: list[dict] = []
    for hit in hits:
        payload = hit.payload or {}
        results.append(
            {
                "text": str(payload.get("text", "")),
                "source": str(payload.get("source", "")),
                "score": float(hit.score or 0.0),
            }
        )
    return results


def collection_count(client: QdrantClient) -> int:
    names = {c.name for c in client.get_collections().collections}
    if settings.qdrant_collection not in names:
        return 0
    info = client.get_collection(settings.qdrant_collection)
    return int(info.points_count or 0)
