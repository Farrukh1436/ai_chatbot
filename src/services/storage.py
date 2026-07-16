import logging
from pathlib import Path
from uuid import uuid4

logger = logging.getLogger(__name__)

MEDIA = Path("media")


def save_pdf(data: bytes, filename: str) -> str:
    MEDIA.mkdir(exist_ok=True)
    safe_name = f"{uuid4().hex}_{Path(filename).name}"
    path = MEDIA / safe_name
    path.write_bytes(data)
    logger.info("Saved PDF %r (%d bytes) to %s", filename, len(data), path)
    return str(path)
