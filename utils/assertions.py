from __future__ import annotations

import json
import pathlib
from functools import lru_cache

from jsonschema import Draft202012Validator

SCHEMA_DIR = pathlib.Path(__file__).resolve().parent.parent / "schemas"
BODY_LIMIT = 500


def _resolve_refs(node, seen=()):
    """把 {"$ref": "booking.json"} 递归替换为文件内容，避免引入 referencing 的复杂度。"""
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and not ref.startswith("#") and ref not in seen:
            target = json.loads((SCHEMA_DIR / ref).read_text(encoding="utf-8"))
            return _resolve_refs(target, seen + (ref,))
        return {k: _resolve_refs(v, seen) for k, v in node.items()}
    if isinstance(node, list):
        return [_resolve_refs(v, seen) for v in node]
    return node


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict:
    path = SCHEMA_DIR / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"schema 不存在：{path}")
    return _resolve_refs(json.loads(path.read_text(encoding="utf-8")))


def assert_schema(payload, schema_name: str, hint: str = ""):
    errors = sorted(
        Draft202012Validator(load_schema(schema_name)).iter_errors(payload),
        key=lambda e: [str(p) for p in e.absolute_path],
    )
    if errors:
        err = errors[0]
        path = "/".join(str(p) for p in err.absolute_path) or "<root>"
        raise AssertionError(
            f"{hint} schema '{schema_name}' 校验失败 @ {path}：{err.message}\n"
            f"实际={json.dumps(payload, ensure_ascii=False)[:BODY_LIMIT]}"
        )
    return payload


def _ctx(resp) -> str:
    """把请求方法和 URL 带进失败信息，失败时不用回看日志找是哪条请求。"""
    parts = []

    request = getattr(resp, "request", None)
    if request is not None:
        url = getattr(resp, "url", None) or getattr(request, "url", "?")
        parts.append(f"{request.method} {url}")

    elapsed = getattr(resp, "elapsed_ms", None)
    if elapsed is not None:
        parts.append(f"{elapsed}ms")

    curl = getattr(resp, "curl", None)
    if curl:
        parts.append(f"复现:\n{curl}")

    return "\n".join(parts)


def expect_status(resp, expected: int, hint: str = ""):
    assert resp.status_code == expected, (
        f"{hint} 期望 {expected}，实际 {resp.status_code}"
        f"\n{_ctx(resp)}"
        f"\nbody={resp.text[:BODY_LIMIT]}"
    )
    return resp


def expect_keys(payload, keys, hint: str = ""):
    missing = [k for k in keys if k not in payload]
    assert not missing, f"{hint} 缺少字段 {missing}；实际 keys={sorted(payload)}"
    return payload


def expect_schema(payload, schema_name: str, hint: str = "", resp=None):
    try:
        return assert_schema(payload, schema_name, hint)
    except AssertionError as exc:
        if resp is None:
            raise
        raise AssertionError(f"{exc}\n{_ctx(resp)}") from None