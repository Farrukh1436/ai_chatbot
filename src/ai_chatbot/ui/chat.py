#!/usr/bin/env python3
"""Minimal NiceGUI chat UI for the AI chatbot."""

from ai_chatbot.services import auth as auth_service
from uuid import UUID
from nicegui import ui, app
from ai_chatbot.db.models import Conversation
from ai_chatbot.db.database import SessionLocal
from openai import AsyncOpenAI
from ai_chatbot.services import chat as chat_services
from ai_chatbot.core.config import settings
from ai_chatbot.ui.conversation import render_conversation_sidebar


# In-memory chat history for this session: (sender, avatar, text, stamp).
# `sender` is either 'user' or 'ai'.
messages: list[tuple[str, str, str, str]] = []
client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=settings.openrouter_api_key
)
USER_AVATAR = "https://robohash.org/user?bgset=bg2"
AI_AVATAR = "https://upload.wikimedia.org/wikipedia/commons/thumb/1/13/ChatGPT-Logo.png/1920px-ChatGPT-Logo.png?_=20230814075517"


async def ai_title(input_data: str):
    try:
        # Forward the user's message to the OpenAI API
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Generate a 3-5 word title for a chat that starts with this message. Reply with the title only, no quotes.",
                },
                {"role": "user", "content": input_data},
            ],
        )
        # Extract and return the AI's response
        return completion.choices[0].message.content.strip().strip('"')

    except Exception as e:
        # Properly handle potential API errors
        ui.notify(f"AI error: {e}", type="negative")
        return "Sorry — I couldn't generate a response."


async def ai_reply(input_data: str) -> str:
    """The main endpoint to handle chat interactions."""
    try:
        # Forward the user's message to the OpenAI API
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": input_data},
            ],
        )
        # Extract and return the AI's response
        return completion.choices[0].message.content

    except Exception as e:
        # Properly handle potential API errors
        ui.notify(f"AI error: {e}", type="negative")
        return "Sorry — I couldn't generate a response."


@ui.refreshable
def chat_messages() -> None:
    if not messages:
        ui.label("No messages yet").classes("mx-auto my-36")
    else:
        for message in messages:
            sent = message.role == "user"
            avatar = USER_AVATAR if sent else AI_AVATAR
            stamp = message.created_at.strftime("%X")
            row = ui.row().classes("w-full items-start no-wrap")
            if sent:
                row.classes("flex-row-reverse")
            with row:
                with ui.column().classes("items-center gap-1"):
                    ui.image(avatar).classes("w-12 h-12 rounded-full")
                    ui.label(stamp).classes("text-xs text-grey-6")
                ui.chat_message(text=message.content, sent=sent)
    ui.run_javascript("window.scrollTo(0, document.body.scrollHeight)")


async def handle_message(conversation: Conversation, user_text: str) -> None:
    ai_answer = await ai_reply(user_text)
    async with SessionLocal() as db:
        await chat_services.create_message(db, conversation, "user", user_text)
        await chat_services.create_message(db, conversation, "ai", ai_answer)
        messages[:] = await chat_services.get_conversation_messages(db, conversation)
    chat_messages.refresh()


@ui.page("/")
async def main():
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
    if user is None:
        ui.navigate.to("/register")
        return
    await render_conversation_sidebar()

    async def send() -> None:
        if not text.value:
            return
        app.storage.user["pending_message"] = text.value
        async with SessionLocal() as db:
            conversation = await chat_services.create_conversation(
                db, user, await ai_title(text.value)
            )
        ui.navigate.to(f"/chat/{conversation.id}")

    with (
        ui.footer().classes("bg-white"),
        ui.column().classes("w-full max-w-3xl mx-auto my-6"),
    ):
        with ui.row().classes("w-full no-wrap items-center"):
            with ui.avatar():
                ui.image(USER_AVATAR)
            text = (
                ui.input(placeholder="Start a new chat...")
                .on("keydown.enter", send)
                .props("rounded outlined input-class=mx-3")
                .classes("flex-grow")
            )


@ui.page("/chat/{conversation_id}")
async def chat(conversation_id: str):
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
    global messages
    if user is None:
        ui.navigate.to("/login")
        return
    try:
        conv_uuid = UUID(conversation_id)
    except ValueError:
        ui.navigate.to("/")
        return
    async with SessionLocal() as db:
        conversation = await chat_services.get_user_conversation(db, conv_uuid, user)
    if conversation is None:
        ui.navigate.to("/")
        return
    async with SessionLocal() as db:
        messages = await chat_services.get_conversation_messages(db, conversation)
    # messages.clear()
    await render_conversation_sidebar(active_id=conversation_id)

    async def send() -> None:
        if not text.value:
            return
        user_text = text.value
        text.value = ""
        await handle_message(conversation, user_text)

    with (
        ui.footer().classes("bg-white"),
        ui.column().classes("w-full max-w-3xl mx-auto my-6"),
    ):
        with ui.row().classes("w-full no-wrap items-center"):
            with ui.avatar():
                ui.image(USER_AVATAR)
            text = (
                ui.input(placeholder="message")
                .on("keydown.enter", send)
                .props("rounded outlined input-class=mx-3")
                .classes("flex-grow")
            )

    await ui.context.client.connected()
    with ui.column().classes("w-full max-w-2xl mx-auto items-stretch"):
        chat_messages()

    pending = app.storage.user.pop("pending_message", None)
    if pending:
        await handle_message(conversation, pending)


# if __name__ in {"__main__", "__mp_main__"}:
#     ui.run()
