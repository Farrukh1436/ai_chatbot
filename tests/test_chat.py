import pytest
import uuid
from services.chat import create_conversation, create_message, list_user_conversations
from services.chat import get_conversation_messages, get_user_conversation
from sqlalchemy import select
from db.models import Message


@pytest.mark.asyncio
async def test_get_user_conversation_owner_asks(db, conversation1, user1):
    assert await get_user_conversation(db, conversation1.id, user1)


@pytest.mark.asyncio
async def test_conversation_per_user(db, conversation1, user2):
    assert await get_user_conversation(db, conversation1.id, user2) is None


@pytest.mark.asyncio
async def test_conversation_for_incorrect_conversation(db, user1):
    assert await get_user_conversation(db, uuid.uuid4(), user1) is None


@pytest.mark.asyncio
async def test_list_conversation_per_user(db, user1, conversation1, conversation2):
    convs = await list_user_conversations(db, user1)
    ids = [c.id for c in convs]
    assert conversation1.id in ids
    assert conversation2.id not in ids
    assert len(convs) == 1


@pytest.mark.asyncio
async def test_create_conversation(db, user1):
    conv = await create_conversation(db, user1, "Test Title")
    assert conv.user_id == user1.id
    assert conv.title == "Test Title"
    assert conv.id is not None


@pytest.mark.asyncio
async def test_create_message(db, conversation1):
    await create_message(db, conversation1, "user", "Hello")
    assert (
        await db.scalar(
            select(Message).where(
                Message.conversation_id == conversation1.id,
                Message.role == "user",
                Message.content == "Hello",
            )
        )
        is not None
    )


@pytest.mark.asyncio
async def test_get_conversation_messages(db, conversation1, message1):
    msgs = await get_conversation_messages(db, conversation1)
    assert len(msgs) == 1
    assert msgs[0].id == message1.id


@pytest.mark.asyncio
async def test_order_messages(db, conversation1):
    msgs = await get_conversation_messages(db, conversation1)
    dates = [msg.created_at for msg in msgs]
    assert dates == sorted(dates)


@pytest.mark.asyncio
async def test_empty_messages(db, conversation2):
    assert await get_conversation_messages(db, conversation2) == []


@pytest.mark.asyncio
async def test_messages_both_ai_user(db, conversation1):
    await create_message(db, conversation1, "user", "hello")
    await create_message(db, conversation1, "ai", "hello2")
    msgs = await get_conversation_messages(db, conversation1)
    roles = [m.role for m in msgs]
    assert "user" in roles
    assert "ai" in roles
