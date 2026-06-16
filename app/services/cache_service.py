from datetime import datetime, timezone
from typing import Optional
import redis


class CacheService:
    """Redis-backed cache for URL lookups. Degrades gracefully when Redis is unavailable."""

    _PREFIX = "url:"

    def __init__(self, client: redis.Redis, default_ttl: int = 3600):
        self._r = client
        self._ttl = default_ttl

    def _key(self, alias: str) -> str:
        return f"{self._PREFIX}{alias}"

    def get(self, alias: str) -> Optional[str]:
        try:
            val = self._r.get(self._key(alias))
            return val.decode() if val else None
        except redis.RedisError:
            return None

    def set(self, alias: str, original_url: str, expires_at: Optional[datetime] = None) -> None:
        try:
            ttl = self._ttl
            if expires_at:
                remaining = int((expires_at - datetime.now(timezone.utc)).total_seconds())
                if remaining <= 0:
                    return
                ttl = min(ttl, remaining)
            self._r.setex(self._key(alias), ttl, original_url)
        except redis.RedisError:
            pass

    def delete(self, alias: str) -> None:
        try:
            self._r.delete(self._key(alias))
        except redis.RedisError:
            pass
