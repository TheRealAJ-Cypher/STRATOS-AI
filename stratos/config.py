from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b"
    ollama_temperature: float = 0.1
    tavily_api_key: str = ""
    sec_user_agent: str = "STRATOS-AI research contact@example.com"
    max_search_results: int = 4
    max_sources: int = 10
    max_pages_per_domain: int = 3
    max_context_chars: int = 16000
    request_timeout: int = 8

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)


settings = Settings()