from __future__ import annotations
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "PlanLens Engine"
    API_V1_STR: str = "/api/v1"
    ROW_SKEW_THRESHOLD: float = 10.0
    MIN_ROWS_REMOVED_FOR_INDEX: int = 1000

    class Config:
        case_sensitive = True

settings = Settings()
