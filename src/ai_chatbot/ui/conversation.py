"""Conversation history sidebar.

UI only — the data loading and actions are left as TODO(backend) hooks.
Call `render_conversation_sidebar(active_id=...)` near the top of your chat
page body (after the auth/ownership checks, before you build the chat column).
"""

from nicegui import ui,app
from ai_chatbot.db.database import SessionLocal
from ai_chatbot.services.chat import create_conversation 
from ai_chatbot.db.models import User,Conversation
from sqlalchemy import select
from ai_chatbot.services.auth import get_current_user

async def render_conversation_sidebar(active_id: str | None = None) -> None:
    
    token = app.storage.user.get("token")

    user = await get_current_user(token)
      
    async def start_new_chat() -> None:
        # TODO(backend): create a new conversation for the logged-in user, then
        # navigate to it, e.g.
        async with SessionLocal() as db:
            conversation = await create_conversation(db, user)
        ui.navigate.to(f"/chat/{conversation.id}")
        #ui.notify("New chat — backend not wired yet", type="info")

    def open_conversation(conversation_id: str) -> None:
        ui.navigate.to(f"/chat/{conversation_id}")

    # TODO(backend): replace this placeholder list with the logged-in user's
    # conversations loaded from the DB, ordered newest first. Each entry needs
    # at least: id, title, stamp. (A conversation has no title yet — you can
    # derive one from its first message, or add a `title` column later.)        
    async with SessionLocal() as db:
        result = await db.execute(
            select(Conversation).where(Conversation.user_id == user.id)
)           

    conversations = result.scalars().all()    # conversations: list[dict] = [
    #     {"id": "demo-1", "title": "Trip planning ideas", "stamp": "Today"},
    #     {"id": "demo-2", "title": "Python async questions", "stamp": "Yesterday"},
    #     {"id": "demo-3", "title": "Resume feedback", "stamp": "Mar 3"},
    # ]

    with ui.left_drawer(value=True).classes("bg-gray-50 p-3"):
        ui.button("New chat", icon="add", on_click=start_new_chat).props(
            "unelevated no-caps"
        ).classes("w-full")
        ui.separator().classes("my-2")

        if not conversations:
            ui.label("No conversations yet").classes("text-sm text-grey-6 mx-auto mt-8")
            return

        with ui.list().props("separator").classes("w-full"):
            for conv in conversations:
                item = ui.item(on_click=lambda c=conv: open_conversation(c.id))
                item.props("clickable")
                if conv.id == active_id:
                    item.classes("bg-blue-100 rounded")
                with item, ui.item_section():
                    ui.label(conv.title).classes("text-sm truncate")
                    ui.label(conv.updated_at).classes("text-xs text-grey-6")