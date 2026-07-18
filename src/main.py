import logging

from fastapi import FastAPI
from ui import chat, auth, admin  # noqa: F401
from nicegui import ui
from core.config import settings
from core.logging_config import setup_logging
from pathlib import Path
from starlette.middleware.sessions import SessionMiddleware
from api import google  # noqa: F401

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Chatbot")
MEDIA = Path("media")
logger.info("AI Chatbot application initialized")
app.add_middleware(SessionMiddleware,secret_key=settings.secret_key)

@app.get("/health")
def health() -> dict[str, str]:
    logger.debug("Health check requested")
    return {"status": "ok"}



ui.run_with(app, storage_secret=settings.secret_key)
if __name__ == "__main__":
    import uvicorn

    logger.info("Starting uvicorn server on 0.0.0.0:8000")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
