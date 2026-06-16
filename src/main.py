from fastapi import FastAPI
from ui import chat, auth, admin  # noqa: F401
from nicegui import ui
from core.config import settings
from pathlib import Path

app = FastAPI(title="AI Chatbot")
MEDIA = Path("media")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# @app.post("/upload")
# async def save_file(file:UploadFile = File(...)) :
#     MEDIA.mkdir(exist_ok=True)
#     file_name =f"{uuid4().hex}_{Path(file.filename).name}"
#     path = MEDIA/file_name
#     data = await file.read()
#     path.write_bytes(data)
#     return {"path": str(path), "filename": file.filename}


ui.run_with(app, storage_secret=settings.secret_key)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
