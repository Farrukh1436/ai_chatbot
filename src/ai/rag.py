from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Document
from services.embeddings import embed


async def retrieve_context(db: AsyncSession, query: str, k: int = 4) -> list[Document]:
    query_vector = await embed(query)
    result = await db.execute(
        select(Document)
        .order_by(Document.embedding.cosine_distance(query_vector))
        .limit(k)
    )
    return list(result.scalars().all())
