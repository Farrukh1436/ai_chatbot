from nicegui import app, ui
from pathlib import Path

_FONTS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
"""


app.add_static_files("/static", str(Path(__file__).parent))


def apply_theme() -> None:
    """Call at the top of every page function."""
    ui.add_head_html(_FONTS)
    ui.add_head_html('<link rel="stylesheet" href="/static/style.css">')
    ui.dark_mode().enable()
    ui.colors(
        primary="#F4A259",
        secondary="#E78FB3",
        accent="#E78FB3",
        dark="#1C1825",
        dark_page="#16131D",
        positive="#5FD0A0",
        negative="#F08A8A",
    )


def brand(title: str = "Assistant") -> None:
    """The brand mark + wordmark used in the sidebar and admin header."""
    with ui.row().classes("items-center gap-2"):
        ui.element("div").classes("brand-mark")
        ui.label(title).classes("font-semibold")


def empty_state(
    title: str = "What's on your mind?",
    subtitle: str = "Ask a question to get started.",
) -> None:
    """The signature empty chat: breathing orb + serif headline."""
    with (
        ui.column()
        .classes("w-full items-center justify-center gap-1")
        .style("min-height:60vh")
    ):
        ui.element("div").classes("orb")
        ui.label(title).classes("display-title")
        ui.label(subtitle).classes("text-muted")
