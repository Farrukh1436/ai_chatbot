import logging

from src.db.models import Feedback
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from sqlalchemy import select

logger = logging.getLogger(__name__)


async def get_feedback(db: AsyncSession, user_id: UUID, message_id: UUID) -> int:
    logger.debug("Fetching feedback user_id=%s message_id=%s", user_id, message_id)
    feedback = await db.scalar(
        select(Feedback.rating).where(
            Feedback.message_id == message_id, Feedback.user_id == user_id
        )
    )
    return feedback


async def set_feedback(
    db: AsyncSession, user_id: UUID, message_id: UUID, rating: int
) -> None:
    logger.info(
        "Setting feedback user_id=%s message_id=%s rating=%s",
        user_id,
        message_id,
        rating,
    )
    existing = await db.scalar(
        select(Feedback).where(
            Feedback.user_id == user_id, Feedback.message_id == message_id
        )
    )
    if existing:
        logger.debug("Updating existing feedback message_id=%s", message_id)
        existing.rating = rating
    else:
        logger.debug("Creating new feedback message_id=%s", message_id)
        db.add(Feedback(user_id=user_id, message_id=message_id, rating=rating))
    await db.commit()
