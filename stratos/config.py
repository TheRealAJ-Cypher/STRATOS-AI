from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b"
    ollama_temperature: float = 0.1
    tavily_api_key: str = ""
    sec_user_agent: str = "STRATOS-AI research contact@example.com"
    max_search_results: int = 5
    max_sources: int = 25
    max_pages_per_domain: int = 4
    request_timeout: int = 15

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

settings = Settings()
