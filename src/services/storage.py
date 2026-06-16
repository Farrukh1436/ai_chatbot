from pathlib import Path
from uuid import uuid4

MEDIA = Path("media")


def save_pdf(data: bytes, filename: str) -> str:
    MEDIA.mkdir(exist_ok=True)
    safe_name = f"{uuid4().hex}_ {Path(filename).name}"
    path = MEDIA / safe_name
    path.write_bytes(data)
    return str(path)
