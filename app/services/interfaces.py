from abc import ABC, abstractmethod
from app.domain.job_posting import JobPosting


class IJobRepository(ABC):
    """Interface for fetching job postings from any data source."""

    @abstractmethod
    def get_active_jobs(self) -> list[JobPosting]:
        """Returns all active job postings."""
        ...


class IVectorStore(ABC):
    """Interface for vector indexing and similarity search."""

    @abstractmethod
    def build_index(self, jobs: list[JobPosting], force_rebuild: bool = False) -> None:
        """Indexes the given jobs."""
        ...

    @abstractmethod
    def search(self, query: str, n_results: int) -> list[dict]:
        """Returns the top-n most similar jobs to the query."""
        ...

    @abstractmethod
    def get_count(self) -> int:
        """Returns the number of indexed documents."""
        ...


class IChatService(ABC):
    """Interface for the RAG chat service."""

    @abstractmethod
    def chat(self, user_message: str, n_results: int) -> dict:
        """Generates a response based on retrieved job postings."""
        ...

    @abstractmethod
    def reset(self) -> None:
        """Clears the conversation history."""
        ...
