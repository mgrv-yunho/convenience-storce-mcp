import time
from typing import Any, Optional


class MemoryCache:
    """TTL 기반 메모리 캐시"""

    def __init__(self, ttl_seconds: int = 21600):
        self._store: dict[str, dict[str, Any]] = {}
        self._ttl = ttl_seconds

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if entry is None:
            return None
        if time.time() > entry["expires_at"]:
            del self._store[key]
            return None
        return entry["value"]

    def set(self, key: str, value: Any) -> None:
        self._store[key] = {
            "value": value,
            "expires_at": time.time() + self._ttl,
        }

    def clear(self) -> None:
        self._store.clear()


cache = MemoryCache(ttl_seconds=21600)  # 6시간
