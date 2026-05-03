from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    # App
    app_name: str = "HR Agent"
    environment: str = "dev"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173"

    # Security
    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # DB / Cache
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/hr_agent"
    redis_url: str = "redis://localhost:6379/0"

    # AI
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = 1536

    # RAG / documents
    rag_max_upload_mb: int = 10
    rag_chunk_tokens: int = 400
    rag_chunk_overlap: int = 80
    rag_top_k: int = 6
    rag_cache_ttl_seconds: int = 300
    rag_allowed_extensions: str = ".pdf,.txt"

    # HR Chat Agent — optional policy text (or path-like blob)
    company_policy_context: str = ""

    @property
    def rag_max_upload_bytes(self) -> int:
        return int(self.rag_max_upload_mb) * 1024 * 1024


settings = Settings()
 
