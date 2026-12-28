from __future__ import annotations

import httpx

from app.config import settings


class EmbeddingError(RuntimeError):
    pass


async def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors: list[list[float]] = []
    async with httpx.AsyncClient(timeout=120.0) as client:
        for text in texts:
            response = await client.post(
                f"{settings.ollama_base_url}/api/embeddings",
                json={"model": settings.ollama_embed_model, "prompt": text},
            )
            if response.status_code >= 400:
                raise EmbeddingError(
                    f"Ollama embeddings failed ({response.status_code}): {response.text}"
                )
            payload = response.json()
            vector = payload.get("embedding")
            if not isinstance(vector, list) or not vector:
                raise EmbeddingError("Ollama returned an empty embedding.")
            vectors.append(vector)
    return vectors


async def embed_query(text: str) -> list[float]:
    vectors = await embed_texts([text])
    return vectors[0]
