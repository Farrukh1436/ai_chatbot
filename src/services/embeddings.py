import asyncio

from google import genai

from core.config import settings

_client = genai.Client(api_key=settings.google_api_key)

EMBED_MODEL = settings.embedding_model
EMBED_DIM = 768


async def embed(text: str) -> list[float]:
    """Embed a single string — used for user queries at search time."""

    def _call() -> list[float]:
        result = _client.models.embed_content(
            model=EMBED_MODEL,
            contents=text,
            config={
                "task_type": "RETRIEVAL_QUERY",
                "output_dimensionality": EMBED_DIM,
            },
        )
        return result.embeddings[0].values

    return await asyncio.to_thread(_call)
