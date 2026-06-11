from fastapi import FastAPI
from ui import chat, auth, admin  # noqa: F401
from nicegui import ui
from core.config import settings

app = FastAPI(title="AI Chatbot")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


ui.run_with(app, storage_secret=settings.secret_key)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
