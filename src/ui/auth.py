import logging
import re

from nicegui import ui, app

from db.database import SessionLocal
from services import auth as auth_service
from ui.theme import apply_theme, brand
from services import otp as otp_service
logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value or ""))


@ui.page("/auth/finish")
def auth_finish(token: str) -> None:
    app.storage.user["token"] = token     
    ui.navigate.to("/")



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
            with ui.row().classes("w-full items-center gap-2 q-my-sm"):
                ui.element("div").classes("flex-grow").style("height:1px;background:var(--border)")
                ui.label("or").classes("text-muted text-xs")
                ui.element("div").classes("flex-grow").style("height:1px;background:var(--border)")

            ui.button(
                "Continue with Google",
                icon="img:https://www.google.com/favicon.ico",
                on_click=lambda: ui.navigate.to("/auth/google/login"),
            ).props("outline no-caps").classes("w-full")


            with ui.row().classes("self-center gap-1 q-mt-md"):
                ui.label("New here?").classes("text-sm text-muted")
                ui.link("Create an account", "/register").classes("text-sm")
    


@ui.page("/register")
def register_page() -> None:
    apply_theme()
    state = {"code_sent": False}

    async def send_code() -> None:
        if not all([email.validate(), password.validate(), confirm.validate()]):
            return
        email.value = email.value.lower()
        try:
            code = await otp_service.create_otp(email.value)
            await otp_service.send_otp_email(email.value, code)
        except Exception as exc:  # noqa: BLE001
            logger.warning("OTP send failed for %s: %s", email.value, exc)
            ui.notify("Couldn't send code, try again", type="negative")
            return
        state["code_sent"] = True
        logger.info("OTP sent to %s", email.value)
        ui.notify("Code sent — check your email", type="positive")

    async def verify_and_register() -> None:
        if not await otp_service.verify_otp(email.value, otp_input.value):
            logger.warning("Invalid OTP attempt for %s", email.value)
            ui.notify("Invalid or expired code", type="negative")
            return
        try:
            async with SessionLocal() as db:
                await auth_service.register_user(db, email.value, password.value)
        except ValueError as exc:
            logger.warning("Registration failed for %s: %s", email.value, exc)
            ui.notify(str(exc), type="negative")
            return
        logger.info("Registration succeeded for %s", email.value)
        app.storage.user["token"] = auth_service.create_access_token({"sub": email.value})
        ui.notify("Account created", type="positive")
        ui.navigate.to("/")

    with (
        ui.column()
        .classes("auth-wrap w-full justify-center items-center")
        .style("min-height:100vh")
    ):
        with ui.card().classes("w-96 p-8 items-stretch gap-0"):
            brand("Assistant")
            ui.label("Create your account").classes("display-title q-mt-md")
            ui.label("Verify your email to continue.").classes("text-muted q-mb-md")

            email = (
                ui.input("Email", validation={
                    "Email is required": lambda v: bool(v),
                    "Enter a valid email": _is_email,
                }).props("outlined").classes("w-full q-mb-sm")
            )
            password = (
                ui.input("Password", password=True, password_toggle_button=True, validation={
                    "Password is required": lambda v: bool(v),
                    "At least 8 characters": lambda v: len(v or "") >= 8,
                }).props("outlined").classes("w-full q-mb-sm")
            )
            confirm = (
                ui.input("Confirm password", password=True, validation={
                    "Passwords do not match": lambda v: v == password.value,
                }).props("outlined").classes("w-full")
            )

            # OTP field — hidden until the code is sent
            otp_input = (
                ui.input("Verification code")
                .props("outlined maxlength=6 inputmode=numeric")
                .classes("w-full q-mt-sm")
                .on("keydown.enter", verify_and_register)
            )
            otp_input.bind_visibility_from(state, "code_sent")

            # buttons swap based on step
            send_btn = ui.button("Send code", on_click=send_code).props("unelevated").classes("w-full q-mt-md")
            send_btn.bind_visibility_from(state, "code_sent", backward=lambda sent: not sent)

            verify_btn = ui.button("Verify & register", on_click=verify_and_register).props("unelevated").classes("w-full q-mt-md")
            verify_btn.bind_visibility_from(state, "code_sent")

            with ui.row().classes("w-full items-center gap-2 q-my-sm"):
                ui.element("div").classes("flex-grow").style("height:1px;background:var(--border)")
                ui.label("or").classes("text-muted text-xs")
                ui.element("div").classes("flex-grow").style("height:1px;background:var(--border)")

            ui.button(
                "Continue with Google",
                icon="img:https://www.google.com/favicon.ico",
                on_click=lambda: ui.navigate.to("/auth/google/login"),
            ).props("outline no-caps").classes("w-full")
            with ui.row().classes("self-center gap-1 q-mt-md"):
                ui.label("Already have an account?").classes("text-sm text-muted")
                ui.link("Sign in", "/login").classes("text-sm")