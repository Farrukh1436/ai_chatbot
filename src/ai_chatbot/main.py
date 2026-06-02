from fastapi import FastAPI

app = FastAPI(title="AI Chatbot")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("ai_chatbot.main:app", host="0.0.0.0", port=8000, reload=True)
