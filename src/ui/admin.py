import logging

from nicegui import app, ui
from sqlalchemy import select, text

from db.database import SessionLocal
from db.models import User, Message, Conversation
from services import auth as auth_service
from services.storage import save_pdf
from services.ingest import ingest_pdf, ingest_url
from ui.theme import apply_theme, brand

logger = logging.getLogger(__name__)


async def build_admin_ui(user) -> None:
    apply_theme()
    # ---- per-client state ----
    sources: list[tuple[str, int]] = []  # (source, chunk_count)
    users: list = []
    messages: list = []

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
        async with SessionLocal() as db:
            result = await db.execute(select(User).order_by(User.created_at.desc()))
            users[:] = list(result.scalars().all())

    async def load_messages() -> None:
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
                "no-caps "
            )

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
            ui.label("No documents ingested yet.").classes("text-muted q-my-md")
            return
        total = sum(c for _, c in sources)
        ui.label(f"{len(sources)} SOURCES · {total} CHUNKS").classes(
            "mono-meta q-mt-md q-mb-sm"
        )
        with ui.list().props("bordered separator").classes("w-full"):
            for source, count in sources:
                with ui.item(), ui.item_section():
                    ui.label(source).classes("text-sm truncate")
                    ui.label(f"{count} chunks").classes("mono-meta")
                with ui.item_section().props("side"):
                    ui.button(
                        icon="delete", on_click=lambda s=source: delete_source(s)
                    ).props("flat round color=negative")

    async def ingest_new_url(url_input) -> None:
        url = url_input.value.strip()
        if not url:
            return
        url_input.value = ""
        logger.info("Admin %s ingesting URL: %s", user.email, url)
        ui.notify(f"Ingesting {url}...", type="info")
        try:
            count = await ingest_url(url)
        except Exception as exc:  # noqa: BLE001
            logger.exception("URL ingest failed for %s: %s", url, exc)
            ui.notify(f"Ingest failed: {exc}", type="negative")
            return
        logger.info("URL ingest stored %d chunks for %s", count, url)
        ui.notify(f"Stored {count} chunks", type="positive")
        await load_sources()
        documents_view.refresh()

    async def handle_pdf_upload(e) -> None:
        logger.info("Admin %s uploading PDF: %s", user.email, e.file.name)
        try:
            data = await e.file.read()
            path = save_pdf(data, e.file.name)
            count = await ingest_pdf(data, e.file.name)
        except Exception as exc:  # noqa: BLE001
            logger.exception("PDF ingest failed for %s: %s", e.file.name, exc)
            ui.notify(f"Ingest failed: {exc}", type="negative")
            return
        logger.info("PDF ingest stored %d chunks for %s (saved to %s)", count, e.file.name, path)
        ui.notify(f"Stored {count} chunks · saved to {path}", type="positive")
        await load_sources()
        documents_view.refresh()

    async def delete_source(source: str) -> None:
        logger.info("Admin %s deleting source: %s", user.email, source)
        async with SessionLocal() as db:
            await db.execute(
                text(
                    "DELETE FROM langchain_pg_embedding "
                    "WHERE cmetadata->>'source' = :src"
                ),
                {"src": source},
            )
            await db.commit()
        logger.info("Deleted source: %s", source)
        ui.notify(f"Deleted {source}", type="positive")
        await load_sources()
        documents_view.refresh()

    # ---------- users tab ----------
    @ui.refreshable
    def users_view() -> None:
        if not users:
            ui.label("No users yet.").classes("text-muted q-my-md")
            return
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
            ui.label("No messages yet.").classes("text-muted q-my-md")
            return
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
    with ui.column().classes("w-full max-w-4xl mx-auto p-6 gap-2"):
        with ui.row().classes("admin-head w-full items-center justify-between"):
            brand("Admin")
            ui.button(
                "Back to chat",
                icon="arrow_back",
                on_click=lambda: ui.navigate.to("/"),
            ).props("flat no-caps")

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
    async with SessionLocal() as db:
        user = await auth_service.get_current_user(db, token) if token else None
    if user is None or not user.is_admin:
        logger.warning("Unauthorized admin access attempt (user=%s)", getattr(user, "email", None))
        ui.navigate.to("/")
        return
    logger.info("Admin panel opened by %s", user.email)
    await build_admin_ui(user)
