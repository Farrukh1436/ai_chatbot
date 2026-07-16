import logging
import re

from nicegui import ui, app

from db.database import SessionLocal
from services import auth as auth_service
from ui.theme import apply_theme, brand

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value or ""))


@ui.page("/login")
def login_page() -> None:
    apply_theme()

    async def submit() -> None:
        if not all([email.validate(), password.validate()]):
            return
        email.value = email.value.lower()
        async with SessionLocal() as db:
            user = await auth_service.authenticate_user(db, email.value, password.value)

        if user is None:
            logger.warning("Login attempt failed for email: %s", email.value)
            ui.notify("Incorrect email or password", type="negative")
            return
        logger.info("Login successful for %s (admin=%s)", user.email, user.is_admin)
        app.storage.user["token"] = auth_service.create_access_token(
            {"sub": user.email}
        )
        ui.navigate.to("/admin" if user.is_admin else "/")

    with (
        ui.column()
        .classes("auth-wrap w-full justify-center items-center")
        .style("min-height:100vh")
    ):
        with ui.card().classes("w-96 p-8 items-stretch gap-0"):
            brand("Assistant")
            ui.label("Welcome back").classes("display-title q-mt-md")
            ui.label("Sign in to pick up where you left off.").classes(
                "text-muted q-mb-md"
            )
            email = (
                ui.input(
                    "Email",
                    validation={
                        "Email is required": lambda v: bool(v),
                        "Enter a valid email": _is_email,
                    },
                )
                .props("outlined")
                .classes("w-full q-mb-sm")
            )
            password = (
                ui.input(
                    "Password",
                    password=True,
                    password_toggle_button=True,
                    validation={"Password is required": lambda v: bool(v)},
                )
                .props("outlined")
                .classes("w-full")
                .on("keydown.enter", submit)
            )
            ui.button("Sign in", on_click=submit).props("unelevated").classes(
                "w-full q-mt-md"
            )
            with ui.row().classes("self-center gap-1 q-mt-md"):
                ui.label("New here?").classes("text-sm text-muted")
                ui.link("Create an account", "/register").classes("text-sm")


@ui.page("/register")
def register_page() -> None:
    apply_theme()

    async def submit() -> None:
        fields_ok = [
            email.validate(),
            password.validate(),
            confirm.validate(),
        ]
        if not all(fields_ok):
            return
        try:
            email.value = email.value.lower()
            async with SessionLocal() as db:
                await auth_service.register_user(db, email.value, password.value)
        except ValueError as exc:
            logger.warning("Registration failed for %s: %s", email.value, exc)
            ui.notify(str(exc), type="negative")
            return
        logger.info("Registration succeeded for %s", email.value)
        ui.notify("Account created — please log in", type="positive")
        app.storage.user["token"] = auth_service.create_access_token(
            {"sub": email.value}
        )
        ui.navigate.to("/")

    with (
        ui.column()
        .classes("auth-wrap w-full justify-center items-center")
        .style("min-height:100vh")
    ):
        with ui.card().classes("w-96 p-8 items-stretch gap-0"):
            brand("Assistant")
            ui.label("Create your account").classes("display-title q-mt-md")
            ui.label("Start a conversation in under a minute.").classes(
                "text-muted q-mb-md"
            )
            email = (
                ui.input(
                    "Email",
                    validation={
                        "Email is required": lambda v: bool(v),
                        "Enter a valid email": _is_email,
                    },
                )
                .props("outlined")
                .classes("w-full q-mb-sm")
            )
            password = (
                ui.input(
                    "Password",
                    password=True,
                    password_toggle_button=True,
                    validation={
                        "Password is required": lambda v: bool(v),
                        "At least 8 characters": lambda v: len(v or "") >= 8,
                    },
                )
                .props("outlined")
                .classes("w-full q-mb-sm")
            )
            confirm = (
                ui.input(
                    "Confirm password",
                    password=True,
                    validation={
                        "Passwords do not match": lambda v: v == password.value,
                    },
                )
                .props("outlined")
                .classes("w-full")
                .on("keydown.enter", submit)
            )
            ui.button("Create account", on_click=submit).props("unelevated").classes(
                "w-full q-mt-md"
            )
            with ui.row().classes("self-center gap-1 q-mt-md"):
                ui.label("Already have an account?").classes("text-sm text-muted")
                ui.link("Sign in", "/login").classes("text-sm")
