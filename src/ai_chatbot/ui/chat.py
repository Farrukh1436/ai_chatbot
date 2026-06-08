#!/usr/bin/env python3
"""Minimal NiceGUI chat UI for the AI chatbot."""

from datetime import datetime
from ai_chatbot.services import auth as auth_service
from uuid import UUID
from nicegui import ui, app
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
        for sender, avatar, text, stamp in messages:
            sent = sender == "user"
            row = ui.row().classes("w-full items-start no-wrap")
            if sent:
                row.classes("flex-row-reverse")
            with row:
                with ui.column().classes("items-center gap-1"):
                    ui.image(avatar).classes("w-12 h-12 rounded-full")
                    ui.label(stamp).classes("text-xs text-grey-6")
                ui.chat_message(text=text, sent=sent)
    ui.run_javascript("window.scrollTo(0, document.body.scrollHeight)")


@ui.page("/")
async def main():
    token = app.storage.user.get("token")
    if token is None or await auth_service.get_current_user(token) is None:
        ui.navigate.to("/register")
        return


@ui.page("/chat/{conversation_id}")
async def chat(conversation_id: str):
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
    if user is None:
        ui.navigate.to("/login")
        return
    try:
        conv_UUID = UUID(conversation_id)
    except ValueError:
        ui.navigate.to("/")
        return
    async with SessionLocal() as db:
        conversation = await chat_services.get_user_conversation(db, conv_UUID, user)
    if conversation is None:
        ui.navigate.to("/")
        return
    await render_conversation_sidebar(active_id=conversation_id)

    async def send() -> None:
        if not text.value:
            return
        user_text = text.value
        messages.append(("user", USER_AVATAR, user_text, datetime.now().strftime("%X")))
        messages.append(
            ("ai", AI_AVATAR, await ai_reply(user_text), datetime.now().strftime("%X"))
        )
        text.value = ""
        chat_messages.refresh()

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


# if __name__ in {"__main__", "__mp_main__"}:
#     ui.run()
