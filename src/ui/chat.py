"""Chat UI — single-page, in-place conversation switching."""

from uuid import UUID

from nicegui import app, ui

from db.database import SessionLocal
from db.models import Conversation, Message
from services import auth as auth_service
from services import chat as chat_services
from services.feedback import set_feedback, get_feedback
from ai.ai_response import ai_reply, ai_title

USER_AVATAR = "https://robohash.org/user?bgset=bg2"
AI_AVATAR = "https://robohash.org/ai?bgset=bg2"


async def build_chat_ui(user, conversation: Conversation | None) -> None:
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
            ui.label("Start a new chat...").classes("mx-auto my-36")
        else:
            for message in messages:
                sent = message.role == "user"
                avatar = USER_AVATAR if sent else AI_AVATAR
                stamp = message.created_at.strftime("%B %d,%Y,%H:%M")

                row = ui.row().classes("w-full items-start no-wrap")
                if sent:
                    row.classes("flex-row-reverse")
                with row:
                    with ui.column().classes("items-center gap-1"):
                        ui.image(avatar).classes("w-12 h-12 rounded-full")
                        ui.label(stamp).classes("text-xs text-grey-6")
                    with ui.column().classes("gap-0"):
                        ui.chat_message(text=message.content, sent=sent)
                        if not sent:  # only AI messages get feedback
                            feedback_buttons(message)
        ui.run_javascript("window.scrollTo(0, document.body.scrollHeight)")

    def feedback_buttons(message) -> None:
        current = getattr(message, "my_rating", None)  # see note below
        with ui.row().classes("gap-1 ml-2"):
            ui.button(
                icon="thumb_up",
                on_click=lambda m=message: vote(m, 1),
            ).props(
                f"flat dense round size=sm {'color=positive' if current == 1 else 'color=grey'}"
            )
            ui.button(
                icon="thumb_down",
                on_click=lambda m=message: vote(m, -1),
            ).props(
                f"flat dense round size=sm {'color=negative' if current == -1 else 'color=grey'}"
            )

    async def vote(message, rating: int) -> None:
        async with SessionLocal() as db:
            await set_feedback(db, user.id, message.id, rating)
        message.my_rating = rating  # remember locally so the icon highlights
        chat_messages.refresh()
        ui.notify("Thanks for the feedback", type="positive")

    @ui.refreshable
    def sidebar() -> None:
        if user.is_admin:  # only admins see this
            ui.button(
                "Admin panel",
                icon="admin_panel_settings",
                on_click=lambda: ui.navigate.to("/admin"),
            ).props("flat no-caps").classes("w-full")
        ui.button("New chat", icon="add", on_click=new_chat).props(
            "unelevated no-caps"
        ).classes("w-full")

        ui.separator().classes("my-2")
        if not conversations:
            ui.label("No conversations yet").classes("text-sm text-grey-6 mx-auto mt-4")
            return
        active = state["conversation"]
        with ui.list().props("separator").classes("w-full"):
            for conv in conversations:
                item = ui.item(on_click=lambda c=conv: open_conversation(c))
                item.props("clickable")
                if active is not None and conv.id == active.id:
                    item.classes("bg-blue-100 rounded")
                with item, ui.item_section():
                    ui.label(conv.title or "Untitled").classes("text-sm truncate")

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
        conv = state["conversation"]
        if conv is None:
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

        ai_answer = await ai_reply(user_text)

        async with SessionLocal() as db:
            await chat_services.create_message(db, conv, "user", user_text)
            await chat_services.create_message(db, conv, "ai", ai_answer)
            messages[:] = await chat_services.get_conversation_messages(db, conv)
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

    # ---- layout ----
    with ui.left_drawer(value=True).classes("bg-gray-50 p-3"):
        sidebar()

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


@ui.page("/")
async def index() -> None:
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
    if user is None:
        ui.navigate.to("/register")
        return
    await build_chat_ui(user, None)


@ui.page("/chat/{conversation_id}")
async def chat(conversation_id: str) -> None:
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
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
    await build_chat_ui(user, conversation)
