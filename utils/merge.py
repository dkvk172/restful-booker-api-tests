"""dict 深合并工具：配置分层与数据工厂共用。"""

from __future__ import annotations

import copy
from typing import Any


def deep_merge(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    """递归合并两个 dict，返回新对象。

    规则：
    - dict 遇 dict 递归合并
    - 其他值（含 list、None）直接覆盖
    - 不修改入参（base 与 overrides 都保持原样）
    """
    merged = copy.deepcopy(base)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged
