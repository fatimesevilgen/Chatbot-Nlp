import os
from dotenv import load_dotenv
from dataclasses import dataclass

load_dotenv()


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: str
    name: str
    user: str
    password: str
    ssl_mode: str

    @property
    def psycopg2_params(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "database": self.name,
            "user": self.user,
            "password": self.password,
            "sslmode": self.ssl_mode,
        }


@dataclass(frozen=True)
class OpenAIConfig:
    api_key: str
    model: str
    temperature: float
    max_tokens: int


@dataclass(frozen=True)
class ChromaConfig:
    path: str
    collection_name: str
    embedding_model: str


@dataclass(frozen=True)
class AppConfig:
    database: DatabaseConfig
    openai: OpenAIConfig
    chroma: ChromaConfig


def load_config() -> AppConfig:
    """Factory function: reads env vars and returns a validated AppConfig."""
    return AppConfig(
        database=DatabaseConfig(
            host=os.environ["DB_HOST"],
            port=os.getenv("DB_PORT", "5432"),
            name=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            ssl_mode=os.getenv("DB_SSL", "require"),
        ),
        openai=OpenAIConfig(
            api_key=os.environ["OPENAI_API_KEY"],
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "1500")),
        ),
        chroma=ChromaConfig(
            path=os.getenv("CHROMA_PATH", "./chroma_db"),
            collection_name=os.getenv("CHROMA_COLLECTION", "job_postings"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
        ),
    )
