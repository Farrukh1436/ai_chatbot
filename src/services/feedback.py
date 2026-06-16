from src.db.models import Feedback
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from sqlalchemy import select


async def get_feedback(db: AsyncSession, user_id: UUID, message_id: UUID) -> int:
    feedback = await db.scalar(
        select(Feedback.rating).where(
            Feedback.message_id == message_id, Feedback.user_id == user_id
        )
    )
    return feedback


async def set_feedback(
    db: AsyncSession, user_id: UUID, message_id: UUID, rating: int
) -> None:
    existing = await db.scalar(
        select(Feedback).where(
            Feedback.user_id == user_id, Feedback.message_id == message_id
        )
    )
    if existing:
        existing.rating = rating
    else:
        db.add(Feedback(user_id=user_id, message_id=message_id, rating=rating))
    await db.commit()
