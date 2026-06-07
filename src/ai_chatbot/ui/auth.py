"""Login and registration pages."""

import re

from nicegui import ui, app
from ai_chatbot.db.database import SessionLocal
from ai_chatbot.services import auth as auth_service
from ai_chatbot.services import chat as chat_service

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value or ""))


@ui.page("/login")
def login_page() -> None:
    async def submit() -> None:
        if not all([email.validate(), password.validate()]):
            return
        async with SessionLocal() as db:
            user = await auth_service.authenticate_user(db, email.value, password.value)

        if user is None:
            ui.notify("Incorrect email or password", type="negative")
            return
        async with SessionLocal() as db:
            conversation = await chat_service.create_conversation(db, user)
        app.storage.user["token"] = auth_service.create_access_token(
            {"sub": user.email}
        )
        ui.navigate.to(f"/chat/{conversation.id}")
        # ui.notify("Login submitted — backend not implemented yet", type="info")

    with ui.column().classes("absolute-center items-center"):
        with ui.card().classes("w-96 p-8 items-stretch"):
            ui.label("Welcome back").classes("text-2xl font-bold self-center")
            ui.label("Log in to continue").classes(
                "text-sm text-grey-6 self-center mb-4"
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
                .classes("w-full")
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
            ui.button("Log in", on_click=submit).props("unelevated").classes(
                "w-full mt-2"
            )
            with ui.row().classes("self-center gap-1 mt-2"):
                ui.label("No account yet?").classes("text-sm")
                ui.link("Register", "/register").classes("text-sm")


@ui.page("/register")
def register_page() -> None:
    async def submit() -> None:
        fields_ok = [
            email.validate(),
            password.validate(),
            confirm.validate(),
        ]
        if not all(fields_ok):
            return
        try:
            async with SessionLocal() as db:
                await auth_service.register_user(db, email.value, password.value)
        except ValueError as exc:
            ui.notify(str(exc), type="negative")
            return
        ui.notify("Account created — please log in", type="positive")
        ui.navigate.to("/login")
        ui.notify("Registration submitted — backend not implemented yet", type="info")

    with ui.column().classes("absolute-center items-center"):
        with ui.card().classes("w-96 p-8 items-stretch"):
            ui.label("Create an account").classes("text-2xl font-bold self-center mb-4")
            email = (
                ui.input(
                    "Email",
                    validation={
                        "Email is required": lambda v: bool(v),
                        "Enter a valid email": _is_email,
                    },
                )
                .props("outlined")
                .classes("w-full")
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
                .classes("w-full")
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
            ui.button("Register", on_click=submit).props("unelevated").classes(
                "w-full mt-2"
            )
            with ui.row().classes("self-center gap-1 mt-2"):
                ui.label("Already have an account?").classes("text-sm")
                ui.link("Log in", "/login").classes("text-sm")
