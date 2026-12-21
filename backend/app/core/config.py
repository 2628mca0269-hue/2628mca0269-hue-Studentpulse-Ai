from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "StudentPulse AI"
    frontend_origin: str = "http://localhost:5173"
    database_url: str
    secret_key: str = Field(min_length=32)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"



settings = Settings()
