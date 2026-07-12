import hashlib
import json
from typing import Any

import redis.asyncio as redis

from core.config import settings

# Single shared connection pool for the whole app.
_client = redis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,  # get/set work with str, not bytes
)


def make_key(namespace: str, *parts: str) -> str:
    """Stable, collision-resistant key: namespace + sha256 of the inputs."""
    raw = "\x00".join(parts)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"{namespace}:{digest}"


async def cache_get_json(key: str) -> Any | None:
    raw = await _client.get(key)
    return json.loads(raw) if raw is not None else None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    await _client.set(key, json.dumps(value), ex=ttl_seconds)


async def cache_delete_prefix(namespace: str) -> None:
    """Invalidate a whole namespace (e.g. after ingesting new docs)."""
    async for k in _client.scan_iter(match=f"{namespace}:*"):
        await _client.delete(k)


async def ping() -> bool:
    return await _client.ping()
