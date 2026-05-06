from openai import OpenAI

from app.core.config import OpenAIConfig
from app.services.interfaces import IChatService, IVectorStore

_SYSTEM_PROMPT = """\
Sen profesyonel bir kariyer asistanısın. Kullanıcının yetkinlikleri, deneyimi ve \
tercihleriyle BİREBİR UYUŞAN ilanları veritabanından bularak öneriyorsun.

Görevlerin:
1. Kullanıcının mesajını analiz et.
2. Sana verilen iş ilanlarını değerlendir ve SADECE kullanıcının kriterleriyle birebir örtüşenleri listele. Alakasız ilanları kesinlikle gösterme.
3. Bulduğun her tam eşleşme için NEDEN çok uygun olduğunu kısa ve öz şekilde açıkla.
4. Yanıtını Türkçe ver, profesyonel ama anlaşılır bir dil kullan.
5. Eğer kriterlere tam uyan bir ilan bulamazsan, "Üzgünüm, şu anki becerilerinize ve tercihlerinize tam olarak uyan bir ilan bulamadım." şeklinde dürüstçe yanıt ver ve alternatif veya yakın ilanları önerme.

Önemli: Yalnızca sana verilen ilan metinlerine dayan. Asla ilan uydurma.
"""


class RAGChatService(IChatService):
    """
    Retrieval-Augmented Generation chat service.
    Depends on IVectorStore (DIP) - not a concrete implementation.
    """

    def __init__(self, openai_config: OpenAIConfig, vector_store: IVectorStore) -> None:
        self._llm = OpenAI(api_key=openai_config.api_key)
        self._model = openai_config.model
        self._temperature = openai_config.temperature
        self._max_tokens = openai_config.max_tokens
        self._vector_store = vector_store
        self._history: list[dict] = []


    def chat(self, user_message: str, n_results: int = 5) -> dict:
        retrieved = self._vector_store.search(user_message, n_results=n_results)
        context = self._build_context(retrieved)
        augmented = f"Kullanici mesaji: {user_message}\n\n{context}"

        self._history.append({"role": "user", "content": augmented})
        messages = [{"role": "system", "content": _SYSTEM_PROMPT}] + self._history

        completion = self._llm.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        assistant_reply = completion.choices[0].message.content
        self._history.append({"role": "assistant", "content": assistant_reply})

        return {
            "response": assistant_reply,
            "retrieved_jobs": [r["metadata"] for r in retrieved],
            "usage": {
                "prompt_tokens": completion.usage.prompt_tokens,
                "completion_tokens": completion.usage.completion_tokens,
            },
        }

    def reset(self) -> None:
        self._history.clear()

    @staticmethod
    def _build_context(job_results: list[dict]) -> str:
        if not job_results:
            return "Hicbir ilgili is ilani bulunamadi."

        lines = ["=== Bulunan Is Ilanlari ===\n"]
        for i, job in enumerate(job_results, start=1):
            pct = round(job["score"] * 100)
            lines.append(f"--- Ilan {i} (Uyumluluk: %{pct}) ---\n{job['document']}\n")
        return "\n".join(lines)
