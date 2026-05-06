from openai import OpenAI
from config import Config
from vector_store import VectorStore

SYSTEM_PROMPT = """Sen bir kariyer asistanısın. Kullanıcının yetkinlikleri, deneyim seviyesi ve tercihleri doğrultusunda PostgreSQL veritabanından alınan gerçek iş ilanlarını ona öneriyorsun.

Görevin:
1. Kullanıcıya aşağıda verilen iş ilanlarını analiz et.
2. Hangilerinin kullanıcıya en uygun olduğunu belirle.
3. Her öneri için NEDEN uygun olduğunu kısaca açıkla.
4. Yanıtını Türkçe ver.
5. Eğer kullanıcının belirttiği kriterlere uyan ilan yoksa bunu dürüstçe söyle.

Önemli: Sadece sana verilen iş ilanı bağlamına dayanarak yanıt ver. Uydurma iş ilanı oluşturma.
"""

class RAGService:
    def __init__(self):
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.vector_store = VectorStore()
        self.conversation_history = []

    def reset_conversation(self):
        """Resets the conversation history."""
        self.conversation_history = []

    def _build_context(self, job_results: list[dict]) -> str:
        """Builds a formatted context string from retrieved job postings."""
        if not job_results:
            return "Hiçbir ilgili iş ilanı bulunamadı."

        context = "=== Bulunan İş İlanları ===\n\n"
        for i, job in enumerate(job_results, 1):
            meta = job["metadata"]
            similarity_pct = job["score"] * 100
            context += (
                f"--- İlan {i} (Uyumluluk: %{similarity_pct:.0f}) ---\n"
                f"{job['document']}\n\n"
            )
        return context

    def chat(self, user_message: str, n_results: int = 5) -> dict:
        """
        Main chat function: retrieves relevant jobs and generates a response.
        Returns a dict with the assistant's response and retrieved job metadata.
        """
        # 1. Retrieve relevant jobs
        retrieved_jobs = self.vector_store.search(user_message, n_results=n_results)
        context = self._build_context(retrieved_jobs)

        # 2. Build the augmented user message
        augmented_message = (
            f"Kullanıcı mesajı: {user_message}\n\n"
            f"Aşağıdaki iş ilanlarını bu kullanıcı için değerlendir:\n\n{context}"
        )

        # 3. Append to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": augmented_message
        })

        # 4. Call OpenAI
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=1500
        )

        assistant_message = response.choices[0].message.content

        # 5. Save assistant response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })

        return {
            "response": assistant_message,
            "retrieved_jobs": [j["metadata"] for j in retrieved_jobs],
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens
            }
        }
