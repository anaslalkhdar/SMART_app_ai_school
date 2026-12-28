# SMART App AI School — Lab EMSI Chatbot

Application Flutter avec authentification **Supabase** et chatbot **EMSI** (RAG texte, audio et photo).

Dépôt : https://github.com/anaslalkhdar/SMART_app_ai_school

Les 20 branches du projet sont listées dans [`BRANCHES.md`](BRANCHES.md).

## Architecture

```
Flutter (auth + chat UI)
   └── POST /chat → FastAPI
                      ├── embeddings / LLM → Ollama
                      └── retrieval → Qdrant
```

## 1. Auth Flutter (déjà en place)

```powershell
flutter pub get
flutter run
```

Fonctions : connexion, inscription, mot de passe oublié (Gmail), page nouveau mot de passe.

Dans Supabase → Authentication → URL Configuration, ajoutez l’URL web Flutter suivie de `/reset-password`.

## 2. Backend RAG

Voir le guide détaillé : [`backend/README.md`](backend/README.md)

Résumé :

```powershell
cd backend
docker compose up -d
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Installer Ollama puis :
# ollama pull nomic-embed-text
# ollama pull llama3.2
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Dans un autre terminal :

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.ingest
```

## 3. Utiliser le chatbot

1. Lancez Flutter et connectez-vous.
2. Menu → **EMSI Chatbot** (ou bouton sur l’accueil).
3. Posez une question sur l’EMSI (filières, campus, admissions…).

API locale par défaut : `http://127.0.0.1:8000` ([`lib/api_config.dart`](lib/api_config.dart)).
