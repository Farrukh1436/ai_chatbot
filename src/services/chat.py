from sqlalchemy.ext.asyncio import AsyncSession
from db.models import User, Conversation, Message
from uuid import UUID
from sqlalchemy import select


async def create_conversation(db: AsyncSession, user: User, title: str):
    new_conversation = Conversation(
        user_id=user.id,
        title=title,
    )
    db.add(new_conversation)
    await db.commit()
    await db.refresh(new_conversation)
    return new_conversation


async def list_user_conversations(db: AsyncSession, user: User) -> list[Conversation]:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
    )
    return list(result.scalars().all())


async def create_message(
    db: AsyncSession, conversation: Conversation, role: str, content: str
):
    new_message = Message(
        conversation_id=conversation.id,
        role=role,
        content=content,
    )
    db.add(new_message)
    await db.commit()
    await db.refresh(new_message)


async def get_conversation_messages(db: AsyncSession, conversation: Conversation):
    message_result = await db.execute(
        select(Message).where(Message.conversation_id == conversation.id)
    )
    messages = message_result.scalars().all()
    return messages


async def get_user_conversation(
    db: AsyncSession, conversation_id: UUID, user: User
) -> Conversation | None:
    conversation = await db.scalar(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    if conversation is None or user is None or conversation.user_id != user.id:
        return None
    return conversation
