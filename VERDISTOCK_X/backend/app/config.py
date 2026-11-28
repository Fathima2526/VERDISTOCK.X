from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "VERDISTOCK X"
    database_url: str = "sqlite:///./verdistock_x.db"
    frontend_origin: str = "http://localhost:5173"
    ollama_enabled: bool = False
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
