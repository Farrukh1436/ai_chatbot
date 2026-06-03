from fastapi import FastAPI
from ai_chatbot.ui import chat  # noqa: F401
from nicegui import ui


app = FastAPI(title="AI Chatbot")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


ui.run_with(app)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("ai_chatbot.main:app", host="0.0.0.0", port=8000, reload=True)
