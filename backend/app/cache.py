import time
from typing import Any, Optional


class QueryCache:
    """In-memory response cache with TTL and instant invalidation after sheet sync."""

    def __init__(self, ttl_seconds: int = 300):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}

    def _normalize_key(self, query: str) -> str:
        return " ".join(query.strip().lower().split())

    def get(self, query: str) -> Optional[Any]:
        key = self._normalize_key(query)
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, query: str, value: Any) -> None:
        key = self._normalize_key(query)
        self._store[key] = (time.time() + self.ttl_seconds, value)

    def invalidate_all(self) -> int:
        count = len(self._store)
        self._store.clear()
        return count

    def size(self) -> int:
        return len(self._store)


query_cache = QueryCache(ttl_seconds=300)