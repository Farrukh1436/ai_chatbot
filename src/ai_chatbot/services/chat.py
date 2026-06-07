from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from ai_chatbot.db.models import User,Conversation
from uuid import UUID
from sqlalchemy import select

async def create_conversation(db: AsyncSession,user:User):
    new_conversation = Conversation(
        user_id = user.id,
    )
    db.add(new_conversation)
    await db.commit()
    await db.refresh(new_conversation)
    return new_conversation

async def get_user_conversation(db: AsyncSession, conversation_id: UUID, email: str) -> Conversation | None: 
    conversation = await db.scalar(select(Conversation).where(Conversation.id==conversation_id))
    user = await db.scalar(select(User).where(User.email==email))
    if conversation is None or user is None or conversation.user_id !=user.id:
        return None
    return conversation