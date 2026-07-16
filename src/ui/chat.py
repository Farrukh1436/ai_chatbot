import logging
from uuid import UUID

from nicegui import app, ui
from types import SimpleNamespace
from datetime import datetime
from db.database import SessionLocal
from db.models import Conversation, Message
from services import auth as auth_service
from services import chat as chat_services
from services.feedback import set_feedback, get_feedback
from ai.ai_response import ai_reply, ai_title
from ui.theme import apply_theme, brand, empty_state

logger = logging.getLogger(__name__)


async def build_chat_ui(user, conversation: Conversation | None) -> None:
    apply_theme()
    # ---- per-client state (NOT module globals) ----
    state: dict = {"conversation": conversation}
    messages: list[Message] = []
    conversations: list[Conversation] = []

    async def load_messages() -> None:
        if state["conversation"] is None:
            messages.clear()
            return
        async with SessionLocal() as db:
            msgs = await chat_services.get_conversation_messages(
                db, state["conversation"]
            )
            for m in msgs:
                m.my_rating = await get_feedback(db, user.id, m.id)
        messages[:] = msgs

    async def load_conversations() -> None:
        async with SessionLocal() as db:
            conversations[:] = await chat_services.list_user_conversations(db, user)

    @ui.refreshable
    def chat_messages() -> None:
        if not messages:
            empty_state()
            return
        for message in messages:
            sent = message.role == "user"
            if getattr(message, "pending", False):
                with ui.row().classes("w-full items-start no-wrap gap-3"):
                    ui.element("div").classes("botmark")
                    ui.html("""
                    <div style="display:inline-flex;gap:5px;padding:14px 16px;background:var(--surface);
                                border:1px solid var(--border);border-radius:16px;">
                      <span style="width:8px;height:8px;border-radius:50%;background:#F4A259;
                                   animation:td 1.2s ease-in-out infinite;"></span>
                      <span style="width:8px;height:8px;border-radius:50%;background:#F4A259;
                                   animation:td 1.2s ease-in-out infinite .2s;"></span>
                      <span style="width:8px;height:8px;border-radius:50%;background:#F4A259;
                                   animation:td 1.2s ease-in-out infinite .4s;"></span>
                    </div>
                    <style>@keyframes td{0%,60%,100%{transform:translateY(0);opacity:.4}30%{transform:translateY(-6px);opacity:1}}</style>
                    """)
                continue
            stamp = message.created_at.strftime("%H:%M")

            row = ui.row().classes("w-full items-start no-wrap gap-3")
            if sent:
                row.classes("flex-row-reverse")
            with row:
                if not sent:
                    ui.element("div").classes("botmark")
                col = ui.column().classes("gap-1")
                if sent:
                    col.classes("items-end")
                with col:
                    ui.chat_message(text=message.content, sent=sent)
                    with ui.row().classes("items-center gap-2 q-pl-xs"):
                        ui.label(stamp).classes("mono-meta")
                        if not sent:  # only AI messages get feedback
                            feedback_buttons(message)
        ui.run_javascript("window.scrollTo(0, document.body.scrollHeight)")

    def feedback_buttons(message) -> None:
        current = getattr(message, "my_rating", None)
        with ui.row().classes("gap-1"):
            ui.button(
                icon="thumb_up",
                on_click=lambda m=message: vote(m, 1),
            ).props(
                f"flat dense size=sm {'color=positive' if current == 1 else 'color=grey'}"
            )
            ui.button(
                icon="thumb_down",
                on_click=lambda m=message: vote(m, -1),
            ).props(
                f"flat dense size=sm {'color=negative' if current == -1 else 'color=grey'}"
            )


    async def remove_conversation(conv) -> None:
        async with SessionLocal() as db:
            await chat_services.delete_conversation(db, conv.id, user)
        if state["conversation"] and state["conversation"].id == conv.id:
            state["conversation"] = None
            messages.clear()
            chat_messages.refresh()
            ui.run_javascript('window.history.replaceState({}, "", "/")')
        await load_conversations()
        sidebar.refresh()
        ui.notify("Conversation deleted", type="positive")
    async def vote(message, rating: int) -> None:
        logger.info("User %s voting rating=%s on message_id=%s", user.email, rating, message.id)
        async with SessionLocal() as db:
            await set_feedback(db, user.id, message.id, rating)
        message.my_rating = rating  # remember locally so the icon highlights
        chat_messages.refresh()
        ui.notify("Thanks for the feedback", type="positive")

    @ui.refreshable
    def sidebar() -> None:
        brand("Assistant")
        ui.button("New chat", icon="add", on_click=new_chat).props(
            "unelevated no-caps"
        ).classes("w-full q-mt-md")
        ui.label("Recent").classes("side-label")
        if conversations:
            active = state["conversation"]
            with ui.list().props("separator").classes("w-full"):
                for conv in conversations:
                    with ui.item() as item:
                        if active is not None and conv.id == active.id:
                            item.classes("conv-active rounded")
                        with ui.item_section().props("clickable").on(
                            "click", lambda c=conv: open_conversation(c)
                        ):
                            ui.label(conv.title or "Untitled").classes("text-sm truncate")
                        with ui.item_section().props("side"):
                            ui.button(icon="delete", on_click=lambda c=conv: remove_conversation(c)).props(
                                "flat dense round size=sm"
                            )
        else:
            ui.label("No conversations yet").classes(
                "text-sm text-muted mx-auto q-mt-md"
            )

    async def open_conversation(conv: Conversation) -> None:
        state["conversation"] = conv
        await load_messages()
        chat_messages.refresh()
        sidebar.refresh()
        ui.run_javascript(f'window.history.replaceState({{}}, "", "/chat/{conv.id}")')

    async def new_chat() -> None:
        state["conversation"] = None
        messages.clear()
        chat_messages.refresh()
        sidebar.refresh()
        ui.run_javascript('window.history.replaceState({}, "", "/")')

    async def handle_message(user_text: str) -> None:
        logger.info("Handling message from %s (length=%d)", user.email, len(user_text))
        conv = state["conversation"]
        if conv is None:
            logger.info("No active conversation; creating a new one for %s", user.email)
            async with SessionLocal() as db:
                conv = await chat_services.create_conversation(
                    db, user, await ai_title(user_text)
                )
            state["conversation"] = conv
            await load_conversations()
            sidebar.refresh()
            ui.run_javascript(
                f'window.history.replaceState({{}}, "", "/chat/{conv.id}")'
            )
        async with SessionLocal() as db:
            await chat_services.create_message(db, conv, "user", user_text)
            messages[:] = await chat_services.get_conversation_messages(db, conv)
        placeholder = SimpleNamespace(
             id=None, role="ai", content="…", created_at=datetime.now(), my_rating=None,
             pending=True,
            )
        messages.append(placeholder)
        chat_messages.refresh()          # user sees "…" bubble right away

        ai_answer = await ai_reply(user_text)

        async with SessionLocal() as db:
            await chat_services.create_message(db, conv, "ai", ai_answer)
            messages[:] = await chat_services.get_conversation_messages(db, conv)
        logger.info("Message handled for conversation_id=%s", conv.id)
        chat_messages.refresh()

    async def send() -> None:
        if not text.value:
            return
        user_text = text.value
        text.value = ""
        await handle_message(user_text)

    # ---- initial data ----
    await load_conversations()
    await load_messages()
    def logout()->None:
        app.storage.user.clear()
        ui.navigate.to("/login")
    # ---- layout ----
    # Sidebar holds only navigation now (admin + user moved to the footer bar).
    with ui.left_drawer(value=True).classes("q-pt-md q-px-md"):
        sidebar()

    # Footer: composer on top, then a full-width bar (user left, admin right).
    with ui.footer().classes("q-pa-none"):
        with ui.column().classes("w-full max-w-3xl mx-auto q-pa-md gap-1"):
            with ui.row().classes("w-full no-wrap items-center composer-inner"):
                text = (
                    ui.input(placeholder="Message Assistant…")
                    .on("keydown.enter", send)
                    .props("borderless input-class=mx-2")
                    .classes("flex-grow")
                )
                ui.button(icon="send", on_click=send).props("unelevated round dense")
            ui.label("Assistant can make mistakes. Check important info.").classes(
                "mono-meta w-full text-center"
            )
        with ui.row().classes(
            "footer-bar w-full items-center justify-between q-px-md q-py-sm no-wrap"
        ):
            with ui.row().classes("items-center gap-2 no-wrap cursor-pointer") as chip:
                with ui.element("div").classes("user-badge"):
                    ui.label((user.email or "?")[0].upper())
                ui.label(user.email).classes("text-sm truncate select-none")
                with ui.menu() as menu:
                    ui.menu_item("Log out", on_click=logout)
            chip.on("click", menu.open)
            if user.is_admin:
                ui.button(
                    "Admin panel",
                    icon="admin_panel_settings",
                    on_click=lambda: ui.navigate.to("/admin"),
                ).props("flat no-caps dense")

    await ui.context.client.connected()
    with ui.column().classes("w-full max-w-2xl mx-auto items-stretch q-py-lg"):
        chat_messages()


@ui.page("/")
async def index() -> None:
    apply_theme()
    token = app.storage.user.get("token")
    async with SessionLocal() as db:
        user = await auth_service.get_current_user(db, token) if token else None
    if user is None:
        logger.info("Unauthenticated access to '/'; redirecting to /register")
        ui.navigate.to("/register")
        return
    logger.info("Rendering index chat for %s", user.email)
    await build_chat_ui(user, None)


@ui.page("/chat/{conversation_id}")
async def chat(conversation_id: str) -> None:
    token = app.storage.user.get("token")
    async with SessionLocal() as db:
        user = await auth_service.get_current_user(db, token) if token else None
    if user is None:
        logger.info("Unauthenticated access to /chat/%s; redirecting to /login", conversation_id)
        ui.navigate.to("/login")
        return
    try:
        conv_uuid = UUID(conversation_id)
    except ValueError:
        logger.warning("Invalid conversation id in URL: %s", conversation_id)
        ui.navigate.to("/")
        return
    async with SessionLocal() as db:
        conversation = await chat_services.get_user_conversation(db, conv_uuid, user)
    if conversation is None:
        logger.warning("Conversation %s not accessible for %s", conversation_id, user.email)
        ui.navigate.to("/")
        return
    logger.info("Rendering conversation %s for %s", conversation_id, user.email)
    await build_chat_ui(user, conversation)
