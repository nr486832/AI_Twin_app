import os
from dataclasses import dataclass, field

@dataclass
class Settings:
    APP_NAME: str = "Personal AI Twin"
    APP_VERSION: str = "1.0.0"

    AI_PROVIDER: str = field(default_factory=lambda: os.getenv("AI_PROVIDER", "mock"))
    DATABRICKS_HOST: str = field(default_factory=lambda: os.getenv("DATABRICKS_HOST", "").rstrip("/"))
    DATABRICKS_TOKEN: str = field(default_factory=lambda: os.getenv("DATABRICKS_TOKEN", ""))
    DATABRICKS_SERVING_ENDPOINT: str = field(default_factory=lambda: os.getenv("DATABRICKS_SERVING_ENDPOINT", ""))

    MAX_IMPORT_BYTES: int = 5 * 1024 * 1024
    MAX_CONTEXT_MESSAGES: int = 20
    CORS_ORIGINS: list = field(default_factory=list)

    def __post_init__(self):
        origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
        self.CORS_ORIGINS = [item.strip() for item in origins.split(",") if item.strip()]

    @property
    def app_name(self):
        return self.APP_NAME

    @property
    def app_version(self):
        return self.APP_VERSION

    @property
    def version(self):
        return self.APP_VERSION

    @property
    def ai_provider(self):
        return self.AI_PROVIDER

    @property
    def cors_origins(self):
        return self.CORS_ORIGINS

    @property
    def frontend_url(self):
        return self.CORS_ORIGINS[0] if self.CORS_ORIGINS else "http://localhost:5173"

settings = Settings()
