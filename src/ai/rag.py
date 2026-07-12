from langchain_core.documents import Document

from db.redis_client import make_key, cache_get_json, cache_set_json
from services.vector_store import vector_store

RETRIEVE_TTL = 60 * 60 * 6  # 6 hours
RETRIEVE_NS = "retrieval"


async def retrieve_context(query: str, k: int = 4):
    key = make_key(RETRIEVE_NS, str(k), query.strip().lower())

    cached = await cache_get_json(key)
    if cached is not None:
        return [Document(**d) for d in cached]

    docs = list(await vector_store.asimilarity_search(query, k=k))

    await cache_set_json(
        key,
        [{"page_content": d.page_content, "metadata": d.metadata} for d in docs],
        RETRIEVE_TTL,
    )
    return docs
