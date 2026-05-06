import chromadb
from chromadb.utils import embedding_functions
from config import Config
from models import JobPostingModel
from database import DatabaseManager

class VectorStore:
    COLLECTION_NAME = "job_postings"

    def __init__(self):
        self.client = chromadb.PersistentClient(path=Config.CHROMA_PATH)
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )

    def build_index(self, force_rebuild: bool = False):
        """Fetches data from PostgreSQL and indexes into ChromaDB."""
        if force_rebuild:
            print("🔄 Force rebuilding index - deleting existing collection...")
            self.client.delete_collection(self.COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                embedding_function=self.embedding_fn,
                metadata={"hnsw:space": "cosine"}
            )

        existing_count = self.collection.count()
        if existing_count > 0 and not force_rebuild:
            print(f"ChromaDB already has {existing_count} indexed job postings. Skipping rebuild.")
            return

        db = DatabaseManager()
        jobs = db.fetch_job_postings()

        if not jobs:
            print("No job postings found in database.")
            return

        documents = []
        metadatas = []
        ids = []

        for job in jobs:
            documents.append(job.to_document_text())
            metadatas.append(job.to_metadata())
            ids.append(job.id)

        # Upsert in batches of 100
        batch_size = 100
        for i in range(0, len(documents), batch_size):
            self.collection.upsert(
                documents=documents[i:i+batch_size],
                metadatas=metadatas[i:i+batch_size],
                ids=ids[i:i+batch_size]
            )

        print(f"Indexed {len(documents)} job postings into ChromaDB.")

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """Search for the most relevant job postings given a user query."""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )
        jobs = []
        for i in range(len(results["ids"][0])):
            jobs.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "score": 1 - results["distances"][0][i]  # Convert cosine distance to similarity
            })
        return jobs

    def get_count(self) -> int:
        return self.collection.count()
