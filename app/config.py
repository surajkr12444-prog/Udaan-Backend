from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "udaan"
    jwt_secret: str = "dev-secret-change-me"
    frontend_origins: str = "http://localhost:5173"
    access_token_minutes: int = 10080

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        origins: list[str] = []
        for item in self.frontend_origins.split(","):
            raw = item.strip().rstrip("/")
            if not raw:
                continue
            parsed = urlsplit(raw)
            if parsed.scheme and parsed.netloc:
                origin = f"{parsed.scheme}://{parsed.netloc}"
            else:
                origin = raw
            if origin not in origins:
                origins.append(origin)
        return origins


settings = Settings()
