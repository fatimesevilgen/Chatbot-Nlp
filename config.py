import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "postgres")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_SSL = os.getenv("DB_SSL", "require")  # Azure PostgreSQL requires SSL
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")

    @classmethod
    def get_db_url(cls):
        return (
            f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}"
            f"@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}?sslmode={cls.DB_SSL}"
        )
