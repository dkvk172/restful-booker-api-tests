"""按测试收集最近的 HTTP 交互，失败时附进 pytest 报告。"""

from __future__ import annotations

MAX_KEEP = 3

_items: list[dict] = []


def reset() -> None:
    _items.clear()


def record(method: str, url: str, status, curl: str, elapsed_ms: int | None = None) -> None:
    _items.append(
        {
            "method": method,
            "url": url,
            "status": status,
            "curl": curl,
            "elapsed_ms": elapsed_ms,
        }
    )
    del _items[:-MAX_KEEP]  # 只保留最近 3 条


def snapshot() -> list[dict]:
    return list(_items)


def format_report(items=None) -> str:
    rows = []
    for item in items if items is not None else snapshot():
        ms = f" {item['elapsed_ms']}ms" if item.get("elapsed_ms") is not None else ""
        rows.append(f"{item['method']} {item['url']} -> {item['status']}{ms}\n{item['curl']}")
    return "\n\n".join(rows)
