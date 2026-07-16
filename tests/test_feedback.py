import pytest

from services.feedback import get_feedback, set_feedback
from sqlalchemy import select, func
from db.models import Feedback


@pytest.mark.asyncio
async def test_set_feedback_creates_new_row(db, user1, message1):
    """A first vote on a message should be saved."""
    await set_feedback(db, user1.id, message1.id, 1)
    assert await get_feedback(db, user1.id, message1.id) == 1


@pytest.mark.asyncio
async def test_set_feedback_updates_existing_row(db, user1, message1):
    """Voting again on the same message should CHANGE the rating, not add a second row."""
    await set_feedback(db, user1.id, message1.id, 1)
    await set_feedback(db, user1.id, message1.id, -1)

    assert await get_feedback(db, user1.id, message1.id) == -1
    assert (
        await db.scalar(
            select(func.count(Feedback.id)).where(
                Feedback.user_id == user1.id, Feedback.message_id == message1.id
            )
        )
        == 1
    )


@pytest.mark.asyncio
async def test_get_deffeedback_returns_none_when_no_vote(db, user1, message1):
    """A message the user hasn't voted on returns None."""
    assert await get_feedback(db, user1.id, message1.id) is None


@pytest.mark.asyncio
async def test_feedback_is_per_user(db, user1, user2, message1):
    """User A's vote must not show up as User B's vote."""
    await set_feedback(db, user1.id, message1.id, 1)
    assert await get_feedback(db, user1.id, message1.id) == 1
    assert await get_feedback(db, user2.id, message1.id) is None
