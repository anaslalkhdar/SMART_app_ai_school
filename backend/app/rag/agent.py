from __future__ import annotations

import httpx
from qdrant_client import QdrantClient

from app.config import settings
from app.rag.embeddings import embed_query
from app.rag.vectordb import search
from app.rag.vision import describe_image

SYSTEM_PROMPT = """Tu es EMSI Chatbot, assistant de l'École Marocaine des Sciences de l'Ingénieur.
Réponds en français, de façon claire et COMPLÈTE.

Règles strictes :
- Utilise UNIQUEMENT le contexte RAG fourni (brochure EMSI) et, si présente,
  la description de l'image envoyée par l'utilisateur.
- N'invente jamais de faits absents du contexte.
- Si la question demande une liste (filières, campus, options, labos, contacts),
  cite TOUS les éléments présents dans le contexte, sans en omettre et sans t'arrêter au milieu.
- Ne coupe jamais une énumération : termine toujours la liste entière.
- Si le contexte est insuffisant, réponds : "Je ne trouve pas cette information dans la brochure EMSI."
"""


def _query_variants(question: str) -> list[str]:
    q = question.strip()
    variants = [q]
    low = q.lower()
    if any(w in low for w in ("filier", "formation", "specialit", "spécialit", "cycle")):
        variants.append(
            "liste complète des filières EMSI IIR IAII Génie Industriel GESI "
            "Génie Civil BTP Génie Financier"
        )
    if any(w in low for w in ("campus", "adresse", "contact", "téléphone", "telephone", "ville")):
        variants.append(
            "campus et contacts EMSI Casablanca Rabat Marrakech Tanger Fès"
        )
    if any(w in low for w in ("labo", "recherche", "innovation")):
        variants.append("laboratoires de recherche EMSI LPRI LSIA LAMIGEP SmartiLab")
    if any(w in low for w in ("option", "iir", "informatique", "cyber", "data", "ia ")):
        variants.append(
            "options IIR IA Data Science Cybersécurité Développement Digital SI"
        )
    # Déduplique en gardant l'ordre
    seen: set[str] = set()
    out: list[str] = []
    for item in variants:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


async def retrieve(client: QdrantClient, question: str) -> list[dict]:
    merged: dict[str, dict] = {}
    for variant in _query_variants(question):
        vector = await embed_query(variant)
        for hit in search(client, vector, top_k=settings.top_k):
            key = hit["text"]
            prev = merged.get(key)
            if prev is None or hit["score"] > prev["score"]:
                merged[key] = hit
    ranked = sorted(merged.values(), key=lambda h: h["score"], reverse=True)
    return ranked[: max(settings.top_k, 8)]


async def generate_answer(
    question: str,
    sources: list[dict],
    image_description: str | None = None,
) -> str:
    context = "\n\n".join(
        f"[source {i + 1} | score={s['score']:.3f}]\n{s['text']}"
        for i, s in enumerate(sources)
    )
    image_block = (
        f"Image envoyée par l'utilisateur (description automatique):\n{image_description}\n\n"
        if image_description
        else ""
    )
    user_prompt = (
        f"Contexte récupéré (RAG):\n{context or '(aucun passage trouvé)'}\n\n"
        f"{image_block}"
        f"Question utilisateur:\n{question}\n\n"
        "Réponds de façon complète. Si c'est une liste, donne TOUTE la liste.\n"
        "Réponse:"
    )
    async with httpx.AsyncClient(timeout=180.0) as http:
        response = await http.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_chat_model,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 1024,
                },
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Ollama chat failed ({response.status_code}): {response.text}"
            )
        payload = response.json()
        message = payload.get("message") or {}
        content = message.get("content")
        if not content:
            raise RuntimeError("Ollama returned an empty answer.")
        return str(content).strip()


async def answer_question(
    client: QdrantClient,
    question: str,
    image_base64: str | None = None,
) -> dict:
    image_description = None
    search_query = question
    if image_base64:
        image_description = await describe_image(image_base64, question)
        search_query = f"{question}\n{image_description}".strip()
    sources = await retrieve(client, search_query)
    answer = await generate_answer(question, sources, image_description)
    return {
        "answer": answer,
        "sources": sources,
        "image_description": image_description,
    }
