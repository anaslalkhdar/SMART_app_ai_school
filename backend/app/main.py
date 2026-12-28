from __future__ import annotations

from pathlib import Path

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.rag.agent import answer_question
from app.rag.chunking import chunk_text
from app.rag.embeddings import EmbeddingError, embed_texts
from app.rag.vectordb import collection_count, get_client, upsert_chunks
from app.rag.vision import VisionError
from app.speech import transcribe

DEFAULT_IMAGE_QUESTION = "Que montre cette image et quel est son lien avec l'EMSI ?"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_BROCHURE = DATA_DIR / "emsi_brochure.txt"

app = FastAPI(title="EMSI Chatbot API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = ""
    image_base64: str | None = None
    session_id: str | None = None


class SourceOut(BaseModel):
    text: str
    score: float
    source: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    image_description: str | None = None


class TranscribeResponse(BaseModel):
    text: str


class IngestRequest(BaseModel):
    path: str | None = None
    text: str | None = None
    source: str = "emsi_brochure"


class IngestResponse(BaseModel):
    chunks: int
    collection: str
    source: str


class HealthResponse(BaseModel):
    status: str
    qdrant: bool
    ollama: bool
    points: int
    embed_model: str
    chat_model: str


async def _ollama_ok() -> bool:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            return response.status_code < 400
    except Exception:
        return False


def _qdrant_ok() -> tuple[bool, int]:
    try:
        client = get_client()
        client.get_collections()
        return True, collection_count(client)
    except Exception:
        return False, 0


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    qdrant, points = _qdrant_ok()
    ollama = await _ollama_ok()
    status = "ok" if qdrant and ollama else "degraded"
    return HealthResponse(
        status=status,
        qdrant=qdrant,
        ollama=ollama,
        points=points,
        embed_model=settings.ollama_embed_model,
        chat_model=settings.ollama_chat_model,
    )


@app.post("/ingest", response_model=IngestResponse)
async def ingest(body: IngestRequest) -> IngestResponse:
    if body.text:
        raw = body.text
        source = body.source
    else:
        path = Path(body.path) if body.path else DEFAULT_BROCHURE
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")
        raw = path.read_text(encoding="utf-8")
        source = body.source or path.name

    chunks = chunk_text(
        raw,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )
    if not chunks:
        raise HTTPException(status_code=400, detail="No chunks produced from input.")

    try:
        vectors = await embed_texts(chunks)
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    client = get_client()
    count = upsert_chunks(client, chunks, vectors, source=source, recreate=True)
    return IngestResponse(
        chunks=count,
        collection=settings.qdrant_collection,
        source=source,
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest) -> ChatResponse:
    question = body.message.strip()
    if not question and not body.image_base64:
        raise HTTPException(status_code=400, detail="Empty message.")
    if not question:
        question = DEFAULT_IMAGE_QUESTION

    qdrant, points = _qdrant_ok()
    if not qdrant:
        raise HTTPException(
            status_code=503,
            detail="Qdrant is unreachable. Start it with: docker compose up -d",
        )
    if points == 0:
        raise HTTPException(
            status_code=503,
            detail="Vector DB is empty. Call POST /ingest first.",
        )
    if not await _ollama_ok():
        raise HTTPException(
            status_code=503,
            detail="Ollama is unreachable. Install Ollama and pull the models.",
        )

    try:
        client = get_client()
        result = await answer_question(client, question, body.image_base64)
    except (EmbeddingError, VisionError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ChatResponse(
        answer=result["answer"],
        sources=[SourceOut(**s) for s in result["sources"]],
        image_description=result["image_description"],
    )


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(file: UploadFile = File(...)) -> TranscribeResponse:
    audio = await file.read()
    if not audio:
        raise HTTPException(status_code=400, detail="Fichier audio vide.")
    try:
        text = await run_in_threadpool(transcribe, audio)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transcription impossible : {exc}") from exc
    if not text:
        raise HTTPException(status_code=422, detail="Aucune parole détectée dans l'audio.")
    return TranscribeResponse(text=text)
