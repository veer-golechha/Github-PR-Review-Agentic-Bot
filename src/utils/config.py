from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Groq Settings
    groq_api_key: str = Field(..., env="GROQ_API_KEY")
    groq_model: str = Field(default="qwen/qwen3-32b")
    
    # GitHub Settings
    github_token: Optional[str] = Field(default=None, env="GITHUB_TOKEN")
    github_webhook_secret: Optional[str] = Field(default=None, env="GITHUB_WEBHOOK_SECRET")
    
    # Agent Settings
    max_files_to_review: int = Field(default=10, env="MAX_FILES_TO_REVIEW")
    max_diff_lines: int = Field(default=500, env="MAX_DIFF_LINES")
    
    # API Settings
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()