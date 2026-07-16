import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./stadium.db")
    USE_FIREBASE: bool = os.getenv("USE_FIREBASE", "false").lower() == "true"

    # Crowd density thresholds (%)
    LOW_THRESHOLD: float = 40.0
    MEDIUM_THRESHOLD: float = 75.0
    ALERT_THRESHOLD: float = 85.0

    # Deployment / environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    # Comma-separated list of allowed origins, e.g. "https://app.example.com,https://admin.example.com"
    # Defaults to "*" for local/demo use. Set explicitly in production.
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "*")

    @property
    def cors_origins(self) -> list[str]:
        if self.ALLOWED_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

settings = Settings()
