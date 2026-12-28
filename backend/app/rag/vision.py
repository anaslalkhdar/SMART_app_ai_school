from __future__ import annotations

import httpx

from app.config import settings

VISION_PROMPT = """Décris précisément cette image en français.
Transcris tout texte visible (titres, logos, noms, chiffres).
Si la question de l'utilisateur concerne l'image, réponds-y brièvement.
Question de l'utilisateur : {question}"""


class VisionError(RuntimeError):
    pass


async def describe_image(image_base64: str, question: str) -> str:
    async with httpx.AsyncClient(timeout=300.0) as http:
        response = await http.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_vision_model,
                "stream": False,
                "options": {"temperature": 0.1},
                "messages": [
                    {
                        "role": "user",
                        "content": VISION_PROMPT.format(
                            question=question or "(aucune)"
                        ),
                        "images": [image_base64],
                    }
                ],
            },
        )
    if response.status_code == 404:
        raise VisionError(
            f"Modèle vision absent. Lancez : ollama pull {settings.ollama_vision_model}"
        )
    if response.status_code >= 400:
        raise VisionError(f"Ollama vision failed ({response.status_code}): {response.text}")
    content = (response.json().get("message") or {}).get("content")
    if not content:
        raise VisionError("Le modèle vision n'a rien renvoyé.")
    return str(content).strip()
