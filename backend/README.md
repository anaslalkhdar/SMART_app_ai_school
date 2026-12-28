# EMSI Chatbot — Backend FastAPI (RAG texte)

Architecture Lab :
Flutter → FastAPI → Qdrant (retrieval) + Ollama (embeddings + LLM)

## Prérequis

1. **Docker Desktop** démarré (Qdrant). Sur cette machine le binaire est souvent sous  
   `%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe`
2. **Ollama** : https://ollama.com (ou `winget install Ollama.Ollama`)  
   Puis :
   ```powershell
   ollama pull nomic-embed-text
   ollama pull llama3.2
   ```
3. **Python 3.10+** (venv recommandé dans `backend/.venv`)

## Démarrage

```powershell
cd backend
docker compose up -d
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Dans un autre terminal (API déjà lancée) :

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.ingest
```

Ou sans serveur :

```powershell
python -m scripts.ingest --direct
```

## Endpoints

| Méthode | Chemin | Rôle |
|---------|--------|------|
| GET | `/health` | Qdrant + Ollama + nombre de points |
| POST | `/ingest` | Indexe la brochure EMSI |
| POST | `/chat` | Question → réponse RAG |

Exemple chat :

```powershell
curl http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d "{\"message\":\"Quelles filières à EMSI ?\"}"
```

## Extension multimodale (hors périmètre actuel)

- Images : embeddings CLIP (ViT) + fusion RRF avec le texte
- Audio : transcription puis même pipeline texte
- Ingestion UI : Streamlit + pymupdf sur PDF brochure
- Agent : LangGraph / MCP tools autour de `retrieve`
