import chromadb
from chromadb.utils import embedding_functions

from app.core.config import ChromaConfig
from app.domain.job_posting import JobPosting
from app.services.interfaces import IVectorStore


class ChromaVectorStore(IVectorStore):
    """
    ChromaDB-backed vector store.
    Implements IVectorStore (Dependency Inversion Principle).
    """

    def __init__(self, config: ChromaConfig) -> None:
        self._config = config
        self._client = chromadb.PersistentClient(path=config.path)
        self._embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=config.embedding_model
        )
        self._collection = self._get_or_create_collection()


    def build_index(self, jobs: list[JobPosting], force_rebuild: bool = False) -> None:
        if force_rebuild:
            print("[VectorStore] Force rebuild: deleting existing collection.")
            self._client.delete_collection(self._config.collection_name)
            self._collection = self._get_or_create_collection()

        if self._collection.count() > 0 and not force_rebuild:
            print(f"[VectorStore] Already indexed {self._collection.count()} documents. Skipping.")
            return

        if not jobs:
            print("[VectorStore] No jobs to index.")
            return

        documents = [job.to_embedding_text() for job in jobs]
        metadatas = [job.to_metadata() for job in jobs]
        ids = [job.id for job in jobs]

        self._upsert_in_batches(documents, metadatas, ids)
        print(f"[VectorStore] Indexed {len(documents)} job postings.")

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        n_results = min(n_results, self._collection.count())
        if n_results == 0:
            return []

        results = self._collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        return [
            {
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "score": round(1 - results["distances"][0][i], 4),
            }
            for i in range(len(results["ids"][0]))
        ]

    def get_count(self) -> int:
        return self._collection.count()


    def _get_or_create_collection(self):
        return self._client.get_or_create_collection(
            name=self._config.collection_name,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def _upsert_in_batches(
        self,
        documents: list[str],
        metadatas: list[dict],
        ids: list[str],
        batch_size: int = 100,
    ) -> None:
        for i in range(0, len(documents), batch_size):
            self._collection.upsert(
                documents=documents[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
                ids=ids[i : i + batch_size],
            )
