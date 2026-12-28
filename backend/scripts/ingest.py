"""Indexe la brochure EMSI dans Qdrant via l'API FastAPI (ou en local).

Usage:
  python -m scripts.ingest
  python -m scripts.ingest --direct
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_FILE = ROOT / "data" / "emsi_brochure.txt"


async def ingest_via_api(base_url: str, path: Path) -> None:
    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            f"{base_url.rstrip('/')}/ingest",
            json={"path": str(path), "source": path.name},
        )
        response.raise_for_status()
        print(response.json())


async def ingest_direct(path: Path) -> None:
    from app.rag.chunking import chunk_text
    from app.rag.embeddings import embed_texts
    from app.rag.vectordb import get_client, upsert_chunks
    from app.config import settings

    text = path.read_text(encoding="utf-8")
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    print(f"Chunks: {len(chunks)}")
    vectors = await embed_texts(chunks)
    count = upsert_chunks(
        get_client(), chunks, vectors, source=path.name, recreate=True
    )
    print(f"Upserted {count} points into {settings.qdrant_collection}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest EMSI brochure into Qdrant")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--direct",
        action="store_true",
        help="Call Qdrant/Ollama directly without the FastAPI server",
    )
    args = parser.parse_args()
    if not args.file.exists():
        raise SystemExit(f"File not found: {args.file}")

    if args.direct:
        asyncio.run(ingest_direct(args.file))
    else:
        asyncio.run(ingest_via_api(args.api, args.file))


if __name__ == "__main__":
    main()
