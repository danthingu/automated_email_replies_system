"""
Configuration management for the Automated Email Support System
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/email_support"
    DATABASE_URL_SYNC: str = "postgresql://user:password@localhost:5432/email_support"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    # Application
    APP_NAME: str = "Automated Email Support System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    MAX_EMAILS_PER_DAY: int = 1000
    
    # Email Processing
    AUTO_RESPONSE_ENABLED: bool = True
    ESCALATION_THRESHOLD: float = 0.7
    MIN_CONFIDENCE_SCORE: float = 0.6
    
    # ChromaDB for RAG
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 100
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
