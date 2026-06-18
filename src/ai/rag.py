from services.vector_store import vector_store


async def retrieve_context(query: str, k: int = 4):
    return list(await vector_store.asimilarity_search(query, k=k))
