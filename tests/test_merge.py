from __future__ import annotations

import pytest

from utils.merge import deep_merge


@pytest.mark.unit
def test_nested_dict_merged_and_siblings_preserved():
    """dict 遇 dict 递归合并：覆盖 b，保留 c。"""
    base = {"a": {"b": 1, "c": 2}}
    overrides = {"a": {"b": 9}}
    result = deep_merge(base, overrides)
    assert result == {"a": {"b": 9, "c": 2}}


@pytest.mark.unit
def test_scalar_override():
    """标量直接覆盖。"""
    result = deep_merge({"t": 10}, {"t": 20})
    assert result["t"] == 20


@pytest.mark.unit
def test_list_replaced_wholesale():
    """list 不递归，整体替换（不是逐元素合并）。"""
    result = deep_merge({"l": [1, 2]}, {"l": [3]})
    assert result["l"] == [3]


@pytest.mark.unit
def test_inputs_not_mutated_and_result_is_deep_copied():
    """不修改入参；且 result 的嵌套 dict 不是 base 的同一引用（deepcopy 生效）。"""
    base = {"a": {"b": 1, "c": 2}}
    overrides = {"a": {"b": 9}}
    base_snapshot = {"a": {"b": 1, "c": 2}}
    overrides_snapshot = {"a": {"b": 9}}

    result = deep_merge(base, overrides)

    # 入参保持原样
    assert base == base_snapshot
    assert overrides == overrides_snapshot
    # 返回值与 base 的嵌套 dict 不是同一对象（deepcopy 而非浅拷贝）
    assert result["a"] is not base["a"]


@pytest.mark.unit
def test_none_overrides_value():
    """None 是普通值，直接覆盖。"""
    result = deep_merge({"x": 1}, {"x": None})
    assert result["x"] is None
