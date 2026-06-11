import asyncio

from google import genai

from core.config import settings

_client = genai.Client(api_key=settings.google_api_key)

EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 768


async def embed(text: str) -> list[float]:
    """Embed a single string — used for user queries at search time."""

    def _call() -> list[float]:
        result = _client.models.embed_content(
            model=EMBED_MODEL,
            contents=text,
            config={
                "task_type": "RETRIEVAL_QUERY",  # query side
                "output_dimensionality": EMBED_DIM,
            },
        )
        return result.embeddings[0].values

    return await asyncio.to_thread(_call)


# async def embed_batch(texts: list[str]) -> list[list[float]]:
#     """Embed many strings in one call — used for ingest."""

#     def _call() -> list[list[float]]:
#         result = _client.models.embed_content(
#             model=EMBED_MODEL,
#             contents=texts,
#             config={"output_dimensionality": EMBED_DIM},
#         )
#         return [e.values for e in result.embeddings]

#     return await asyncio.to_thread(_call)
