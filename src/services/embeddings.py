import asyncio

from openai import AsyncClient
from core.config import settings

_client = AsyncClient(api_key=settings.openai_api_key)

EMBED_MODEL = settings.embedding_model
EMBED_DIM = 1536


async def embed(text: str) -> list[float]:
    """Embed a single string — used for user queries at search time."""

    async def _call() -> list[float]:
        result = await _client.embeddings.create(
            model=EMBED_MODEL, input=text, dimensions=EMBED_DIM
        )
        return result.embeddings[0].values

    return await asyncio.to_thread(_call)
