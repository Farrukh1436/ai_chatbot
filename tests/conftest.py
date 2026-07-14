import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from services.auth import get_password_hash
from db.base import Base
from db.models import Message,User,Feedback,Conversation
from core.config import settings
from typing import Literal



@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """A fresh database session with empty tables for each test."""
    engine = create_async_engine(settings.testdb_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture 
async def user1(db)->User:
    new_user = User(
        email = "test@gmail.com",
        password_hash = await get_password_hash("Test_12345")
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@pytest_asyncio.fixture 
async def user2(db)->User:
    new_user = User(
        email = "test2@gmail.com",
        password_hash = await get_password_hash("Test_1234")
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@pytest_asyncio.fixture 
async def user3(db)->User:
    new_user = User(
        email = "test3@gmail.com",
        password_hash = await get_password_hash("Test_1234")
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@pytest_asyncio.fixture 
async def conversation1(db,user1)->Conversation:
    new_conversation = Conversation(
        user_id = user1.id,
        title = "Test Title")
    db.add(new_conversation)
    await db.commit()
    await db.refresh(new_conversation)
    return new_conversation




@pytest_asyncio.fixture 
async def conversation2(db,user2)->Conversation:
    new_conversation = Conversation(
        user_id = user2.id,
        title = "Test Title")
    db.add(new_conversation)
    await db.commit()
    await db.refresh(new_conversation)
    return new_conversation



@pytest_asyncio.fixture 
async def message1(db,conversation1)->Message:
    new_message = Message(
        conversation_id = conversation1.id,
        role = 'user',
        content="Hello"
        )
    db.add(new_message)
    await db.commit()
    await db.refresh(new_message)
    return new_message

@pytest_asyncio.fixture 
async def message1_1(db,conversation1)->Message:
    new_message = Message(
        conversation_id = conversation1.id,
        role = 'ai',
        content="Hello11"
        )
    db.add(new_message)
    await db.commit()
    await db.refresh(new_message)
    return new_message



# @pytest_asyncio.fixture 
# async def feedback(db,user,message)->Feedback:
#     new_feedback = Feedback(
#         message_id = message.id,
#         userIid = user.id,
#         rating = 1)
#     db.add(new_feedback)
#     await db.commit()
#     await db.refresh(new_feedback)
#     return  new_feedback


