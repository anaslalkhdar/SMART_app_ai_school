$ErrorActionPreference = "Stop"
Set-Location "c:\lab_flutter\smart_app_pi_lakhdar"

function Commit-Paths {
    param(
        [string]$Branch,
        [string]$Message,
        [string[]]$Paths
    )
    git checkout develop | Out-Null
    git checkout -b $Branch | Out-Null
    git add -- $Paths
    $status = git status --porcelain
    if (-not $status) {
        throw "Nothing to commit on $Branch"
    }
    git commit -m $Message | Out-Null
    git checkout develop | Out-Null
    git merge --no-ff $Branch -m "Merge $Branch into develop" | Out-Null
    Write-Output "created $Branch"
}

git init -b main
git add .gitignore
git commit -m "Initial commit: ignore build artifacts, venv and local secrets"

git checkout -b develop

Commit-Paths "feature/flutter-base" "Add Flutter project scaffolding" @(
    "analysis_options.yaml", "pubspec.yaml", "pubspec.lock", ".metadata",
    ".flutter-plugins-dependencies", "android", "ios", "linux", "macos",
    "windows", "web", "test", "assets"
)

Commit-Paths "feature/supabase-local" "Add local Supabase configuration" @(
    "supabase/config.toml", "lib/supabase_config.dart"
)

Commit-Paths "feature/auth-login" "Add login page" @("lib/screens/login_page.dart")

Commit-Paths "feature/auth-register" "Add registration page" @("lib/screens/register_page.dart")

Commit-Paths "feature/password-recovery" "Add password recovery flow" @(
    "lib/screens/reset_password_page.dart",
    "lib/recovery_link.dart",
    "lib/recovery_link_uri.dart",
    "lib/recovery_link_uri_web.dart",
    "lib/recovery_link_uri_stub.dart"
)

Commit-Paths "feature/backend-fastapi" "Add FastAPI backend, Qdrant compose and dependencies" @(
    "backend/requirements.txt",
    "backend/docker-compose.yml",
    "backend/app/__init__.py",
    "backend/app/config.py",
    "backend/app/main.py",
    "backend/scripts/__init__.py"
)

Commit-Paths "feature/brochure-corpus" "Add EMSI brochure corpus built from the PDF" @(
    "backend/data/Brochure-EMSI.pdf",
    "backend/data/emsi_brochure_raw.txt",
    "backend/data/emsi_brochure.txt",
    "backend/scripts/build_brochure_corpus.py"
)

Commit-Paths "feature/rag-pipeline" "Add brochure chunking and Ollama embeddings" @(
    "backend/app/rag/__init__.py",
    "backend/app/rag/chunking.py",
    "backend/app/rag/embeddings.py"
)

Commit-Paths "feature/qdrant-ingest" "Add Qdrant vector store and ingest script" @(
    "backend/app/rag/vectordb.py",
    "backend/scripts/ingest.py"
)

Commit-Paths "feature/rag-agent" "Add multi-query RAG agent" @("backend/app/rag/agent.py")

Commit-Paths "feature/chatbot-ui" "Add Flutter chatbot screen and API client" @(
    "lib/api_config.dart",
    "lib/services/chat_api.dart",
    "lib/screens/chatbot_page.dart"
)

Commit-Paths "feature/home-page" "Add home page with drawer and chatbot entry" @(
    "lib/screens/home_page.dart"
)

Commit-Paths "feature/auth-gate" "Add AuthGate session routing" @("lib/main.dart")

Commit-Paths "feature/audio-whisper" "Add local Whisper speech-to-text" @("backend/app/speech.py")

Commit-Paths "feature/photo-vision" "Add vision model image description" @("backend/app/rag/vision.py")

Commit-Paths "feature/docs-backend" "Add backend setup guide" @("backend/README.md")

Commit-Paths "docs/llmography-audit" "Add LLMography audit report" @("docs/llmography")

Commit-Paths "docs/project-readme" "Add project README and branch index" @(
    "README.md", "BRANCHES.md", "scripts/publish_github.ps1"
)

git checkout main
git merge --no-ff develop -m "Merge develop into main: complete SMART App AI School"
git branch
