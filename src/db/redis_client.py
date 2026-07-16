import hashlib
import json
import logging
from typing import Any

import redis.asyncio as redis

from core.config import settings

logger = logging.getLogger(__name__)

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
    logger.debug("Cache GET %s -> %s", key, "hit" if raw is not None else "miss")
    return json.loads(raw) if raw is not None else None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    logger.debug("Cache SET %s (ttl=%ss)", key, ttl_seconds)
    await _client.set(key, json.dumps(value), ex=ttl_seconds)


async def cache_delete_prefix(namespace: str) -> None:
    """Invalidate a whole namespace (e.g. after ingesting new docs)."""
    logger.info("Invalidating cache namespace: %s", namespace)
    deleted = 0
    async for k in _client.scan_iter(match=f"{namespace}:*"):
        await _client.delete(k)
        deleted += 1
    logger.info("Deleted %d keys from namespace %s", deleted, namespace)


async def ping() -> bool:
    result = await _client.ping()
    logger.debug("Redis ping -> %s", result)
    return result
