"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    ollama_model: str = "llama3.2"
    ollama_base_url: str = "http://localhost:11434"
    chatbot_api_host: str = "0.0.0.0"
    chatbot_api_port: int = 8000
    database_path: str = "database/health_assistant.db"

    # Workflow engine: direct runs CrewAI in-process. n8n support is deprecated in this
    # simplified distribution to avoid external orchestration dependency during local runs.
    workflow_engine: str = "direct"
    # Leave webhook URL empty when not using n8n
    n8n_webhook_url: str = ""
    n8n_api_base_url: str = "http://localhost:8000"

    @property
    def db_file(self) -> Path:
        root = Path(__file__).resolve().parent
        return (root / self.database_path).resolve()


settings = Settings()
