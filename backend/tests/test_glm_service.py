"""
Unit tests for the GLM service layer.
These test the parts that don't require a live API: guardrails,
cache, JSON parsing. The happy path is covered at the route level.
"""
from __future__ import annotations

import pytest

from app.services.cache import LRUCache
from app.services.glm_service import GLMService, InputGuardrail


# ---- Guardrails ----
class TestInputGuardrail:
    def test_truncate_short_text_passes_through(self):
        text, truncated = InputGuardrail.truncate("hi", max_chars=100)
        assert text == "hi"
        assert truncated is False

    def test_truncate_long_text_keeps_tail(self):
        text, truncated = InputGuardrail.truncate("abcdefghij", max_chars=4)
        assert text == "ghij"
        assert truncated is True

    def test_validate_empty_dict_raises(self):
        with pytest.raises(ValueError):
            InputGuardrail.validate_user_data({})

    def test_validate_non_dict_raises(self):
        with pytest.raises(ValueError):
            InputGuardrail.validate_user_data("not a dict")  # type: ignore[arg-type]


# ---- JSON parser ----
class TestJsonParser:
    def test_plain_json_parses(self):
        parsed = GLMService._safe_parse_json('{"a": 1}')
        assert parsed == {"a": 1}

    def test_fenced_json_parses(self):
        parsed = GLMService._safe_parse_json('```json\n{"a": 1}\n```')
        assert parsed == {"a": 1}

    def test_unfenced_fence_parses(self):
        parsed = GLMService._safe_parse_json('```\n{"a": 1}\n```')
        assert parsed == {"a": 1}

    def test_junk_returns_none(self):
        assert GLMService._safe_parse_json("not json at all") is None

    def test_array_root_returns_none(self):
        # We require a JSON object at the root.
        assert GLMService._safe_parse_json("[1,2,3]") is None


# ---- Cache ----
class TestLRUCache:
    def test_set_and_get(self):
        c = LRUCache(max_items=3, ttl_seconds=60)
        c.set("k", {"v": 1})
        assert c.get("k") == {"v": 1}

    def test_missing_key_returns_none(self):
        c = LRUCache()
        assert c.get("nope") is None

    def test_eviction_on_max_items(self):
        c = LRUCache(max_items=2, ttl_seconds=60)
        c.set("a", 1)
        c.set("b", 2)
        c.set("c", 3)  # evicts "a"
        assert c.get("a") is None
        assert c.get("b") == 2
        assert c.get("c") == 3

    def test_cache_key_deterministic(self):
        k1 = GLMService._cache_key("sys", "task", "data")
        k2 = GLMService._cache_key("sys", "task", "data")
        k3 = GLMService._cache_key("sys", "task", "different")
        assert k1 == k2
        assert k1 != k3
