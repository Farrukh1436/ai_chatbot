"""Admin panel — knowledge-base (documents) management."""

from nicegui import app, ui
from sqlalchemy import select,text

from db.database import SessionLocal
from db.models import User, Message, Conversation
from services import auth as auth_service
from services.storage import save_pdf
from services.ingest import ingest_pdf,ingest_url

 


async def build_admin_ui(user) -> None:
    # ---- per-client state ----
    sources: list[tuple[str, int]] = []  # (source, chunk_count)
    users: list = []  # TODO(backend): list[User]
    messages: list = []  # TODO(backend): recent messages

    # ---------- data loaders ----------
    async def load_sources() -> None:
        async with SessionLocal() as db:
            result = await db.execute(
                text(
                    "SELECT cmetadata->>'source' AS source, COUNT(*) AS cnt "
                    "FROM langchain_pg_embedding "
                    "GROUP BY cmetadata->>'source' "
                    "ORDER BY cnt DESC"
                )
            )
            sources[:] = [(row.source, row.cnt) for row in result.all()]        

    async def load_users() -> None:
        # TODO(backend): load all users, e.g.
        async with SessionLocal() as db:
            result = await db.execute(select(User).order_by(User.created_at.desc()))
            users[:] = list(result.scalars().all())

    async def load_messages() -> None:
        # TODO(backend): load recent messages across all conversations, e.g.
        #   join Message -> Conversation -> User so you can show who sent what
        async with SessionLocal() as db:
            result = await db.execute(
                select(Message, User.email)
                .join(Conversation, Message.conversation_id == Conversation.id)
                .join(User, Conversation.user_id == User.id)
                .order_by(Message.created_at.desc())
                .limit(100)
            )

            messages[:] = list(result.all())

    # ---------- documents tab ----------
    @ui.refreshable
    def documents_view() -> None:
        # --- add new entry: choose URL or PDF ---
        with ui.card().classes("w-full"):
            ui.label("Add to knowledge base").classes("text-sm font-medium")
            source_type = ui.toggle({"url": "URL", "pdf": "PDF"}, value="url").props(
                "no-caps"
            )

            # URL input (shown when type == url)
            with (
                ui.row()
                .classes("w-full no-wrap items-center gap-2")
                .bind_visibility_from(source_type, "value", value="url")
            ):
                url_input = (
                    ui.input(placeholder="https://example.com/page")
                    .props("outlined dense")
                    .classes("flex-grow")
                )
                ui.button(
                    "Ingest URL",
                    icon="add",
                    on_click=lambda: ingest_new_url(url_input),
                ).props("unelevated")

            # PDF upload (shown when type == pdf) — UI only
            with (
                ui.column()
                .classes("w-full")
                .bind_visibility_from(source_type, "value", value="pdf")
            ):
                ui.upload(
                    label="Select a PDF to ingest",
                    auto_upload=True,
                    on_upload=handle_pdf_upload,
                ).props("accept=.pdf").classes("w-full")

        # --- existing sources list ---
        if not sources:
            ui.label("No documents ingested yet.").classes("text-grey-6 my-4")
            return
        total = sum(c for _, c in sources)
        ui.label(f"{len(sources)} sources · {total} chunks").classes(
            "text-sm text-grey-6 mt-4 mb-2"
        )
        with ui.list().props("bordered separator").classes("w-full"):
            for source, count in sources:
                with ui.item(), ui.item_section():
                    ui.label(source).classes("text-sm truncate")
                    ui.label(f"{count} chunks").classes("text-xs text-grey-6")
                with ui.item_section().props("side"):
                    ui.button(
                        icon="delete", on_click=lambda s=source: delete_source(s)
                    ).props("flat round color=negative")

    async def ingest_new_url(url_input) -> None:
        url = url_input.value.strip()
        if not url:
            return
        url_input.value = ""
        ui.notify(f"Ingesting {url}...", type="info")
        try:
            count = await ingest_url(url=url)
        except Exception as exc:  # noqa: BLE001
            ui.notify(f"Ingest failed: {exc}", type="negative")
            return
        ui.notify(f"Stored {count} chunks", type="positive")
        await load_sources()
        documents_view.refresh()

    async def handle_pdf_upload(e) -> None:
        # TODO(backend): you write this. `e.content` is the uploaded file (bytes),
        # `e.name` is the filename. Read the PDF, chunk, embed, store with
        # source=e.name, then:
        #   await load_sources(); documents_view.refresh()
        # ui.notify(f"Received {e.name} — PDF ingestion not wired yet", type="info")

        # print([a for a in dir(e.file) if not a.startswith("_")])
        try:
            data = await e.file.read()
            path = save_pdf(data, e.file.name)
            count = await ingest_pdf(data, e.file.name)
        except Exception as exc:  # noqa: BLE001
            ui.notify(f"Ingest failed: {exc}", type="negative")
            return
        ui.notify(f"Stored {count} chunks and file is saved in {path}", type="positive")
        await load_sources()
        documents_view.refresh()

    async def delete_source(source: str) -> None:
        # async with SessionLocal() as db:
        #     await db.execute(delete(Document).where(Document.source == source))
        #     await db.commit()
        ui.notify(f"Deleted {source}", type="positive")
        await load_sources()
        documents_view.refresh()

    # ---------- users tab ----------
    @ui.refreshable
    def users_view() -> None:
        if not users:
            ui.label("No users to show (backend not wired yet).").classes(
                "text-grey-6 my-4"
            )
            return
        # TODO(backend): render real rows. Expected columns below.
        columns = [
            {"name": "email", "label": "Email", "field": "email", "align": "left"},
            {"name": "is_admin", "label": "Admin", "field": "is_admin"},
            {"name": "created_at", "label": "Joined", "field": "created_at"},
        ]
        rows = [
            {
                "email": u.email,
                "is_admin": u.is_admin,
                "created_at": u.created_at.strftime("%Y-%m-%d"),
            }
            for u in users
        ]
        ui.table(columns=columns, rows=rows, row_key="email").classes("w-full")

    # ---------- messages tab ----------
    @ui.refreshable
    def messages_view() -> None:
        if not messages:
            ui.label("No messages to show (backend not wired yet).").classes(
                "text-grey-6 my-4"
            )
            return
        # TODO(backend): render real rows. Expected columns below.
        columns = [
            {"name": "user", "label": "User", "field": "user", "align": "left"},
            {"name": "role", "label": "Role", "field": "role"},
            {
                "name": "content",
                "label": "Message",
                "field": "content",
                "align": "left",
            },
            {"name": "created_at", "label": "When", "field": "created_at"},
        ]
        rows = [
            {
                "user": email,
                "role": m.role,
                "content": m.content[:80],
                "created_at": m.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for m, email in messages
        ]
        ui.table(columns=columns, rows=rows, row_key="created_at").classes("w-full")

    # ---- initial data ----
    await load_sources()
    await load_users()
    await load_messages()

    # ---- layout ----
    with ui.column().classes("w-full max-w-4xl mx-auto p-6 gap-4"):
        with ui.row().classes("w-full items-center justify-between"):
            ui.label("Admin panel").classes("text-2xl font-bold")
            ui.button("Back to chat", on_click=lambda: ui.navigate.to("/")).props(
                "flat no-caps"
            )

        with ui.tabs().classes("w-full") as tabs:
            ui.tab("documents", label="Knowledge base", icon="description")
            ui.tab("users", label="Users", icon="people")
            ui.tab("messages", label="Messages", icon="chat")

        with ui.tab_panels(tabs, value="documents").classes("w-full"):
            with ui.tab_panel("documents"):
                documents_view()
            with ui.tab_panel("users"):
                users_view()
            with ui.tab_panel("messages"):
                messages_view()


@ui.page("/admin")
async def admin() -> None:
    token = app.storage.user.get("token")
    user = await auth_service.get_current_user(token) if token else None
    if user is None or not user.is_admin:
        ui.navigate.to("/")
        return
    await build_admin_ui(user)
