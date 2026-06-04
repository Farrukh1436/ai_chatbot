from fastapi import FastAPI
from ai_chatbot.ui import chat, auth  # noqa: F401
from nicegui import ui
from ai_chatbot.core.config import settings
from ai_chatbot.api import auth as auth_api

app = FastAPI(title="AI Chatbot")
app.include_router(auth_api.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


ui.run_with(app, storage_secret=settings.secret_key)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("ai_chatbot.main:app", host="0.0.0.0", port=8000, reload=True)
