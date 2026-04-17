"""
In-memory LRU cache with TTL.

Used by the GLM service to avoid paying for identical reasoning twice
within a session. Not persistent — that's intentional for the hackathon
scope. For production, swap in Redis behind the same interface.
"""
from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any


class LRUCache:
    """Thread-unsafe but FastAPI's async model keeps this fine for hackathon."""

    def __init__(self, max_items: int = 256, ttl_seconds: int = 3600):
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._max_items = max_items
        self._ttl = ttl_seconds

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        inserted_at, value = entry
        if time.time() - inserted_at > self._ttl:
            # Stale — drop it.
            self._store.pop(key, None)
            return None
        # Mark as recently used.
        self._store.move_to_end(key)
        return value

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (time.time(), value)
        self._store.move_to_end(key)
        while len(self._store) > self._max_items:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)
