from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_chat_model: str = "llama3.2"
    ollama_vision_model: str = "qwen2.5vl:3b"
    whisper_model: str = "small"
    whisper_language: str = "fr"
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_collection: str = "emsi_brochure"
    top_k: int = 8
    chunk_size: int = 160
    chunk_overlap: int = 32
    embed_dim: int = 768


settings = Settings()
