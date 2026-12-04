from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "MediScan AI"
    secret_key: str = "change-this-development-secret"
    database_url: str = "sqlite:///./mediscan.db"
    openai_api_key: str = ""
    openai_model: str = "gpt-6.2-sol"
    max_upload_mb: int = 15
    cors_origins: str = "http://localhost:8501"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
