import logging

from sqlalchemy.ext.asyncio import AsyncSession
from db.models import User, Conversation, Message
from uuid import UUID
from sqlalchemy import select

logger = logging.getLogger(__name__)


async def create_conversation(db: AsyncSession, user: User, title: str):
    logger.info("Creating conversation for user_id=%s title=%r", user.id, title)
    new_conversation = Conversation(
        user_id=user.id,
        title=title,
    )
    db.add(new_conversation)
    await db.commit()
    await db.refresh(new_conversation)
    logger.info("Conversation created id=%s", new_conversation.id)
    return new_conversation


async def list_user_conversations(db: AsyncSession, user: User) -> list[Conversation]:
    logger.debug("Listing conversations for user_id=%s", user.id)
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
    )
    conversations = list(result.scalars().all())
    logger.debug("Found %d conversations for user_id=%s", len(conversations), user.id)
    return conversations


async def create_message(
    db: AsyncSession, conversation: Conversation, role: str, content: str
):
    logger.info(
        "Creating message conversation_id=%s role=%s length=%d",
        conversation.id,
        role,
        len(content or ""),
    )
    new_message = Message(
        conversation_id=conversation.id,
        role=role,
        content=content,
    )
    db.add(new_message)
    await db.commit()
    await db.refresh(new_message)
    logger.debug("Message created id=%s", new_message.id)

async def delete_conversation(db:AsyncSession,conversation_id:UUID,user)->bool:
    conv = await get_user_conversation(db,conversation_id,user)
    if conv is None:
        return False
    await db.delete(conv)
    await db.commit()
    return True
async def get_conversation_messages(db: AsyncSession, conversation: Conversation):
    logger.debug("Loading messages for conversation_id=%s", conversation.id)
    message_result = await db.execute(
        select(Message).where(Message.conversation_id == conversation.id)
    )
    messages = message_result.scalars().all()
    logger.debug(
        "Loaded %d messages for conversation_id=%s", len(messages), conversation.id
    )
    return messages


async def get_user_conversation(
    db: AsyncSession, conversation_id: UUID, user: User
) -> Conversation | None:
    conversation = await db.scalar(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    if conversation is None or user is None or conversation.user_id != user.id:
        logger.warning(
            "Access denied or not found for conversation_id=%s user_id=%s",
            conversation_id,
            getattr(user, "id", None),
        )
        return None
    logger.debug("Resolved conversation_id=%s for user_id=%s", conversation_id, user.id)
    return conversation
