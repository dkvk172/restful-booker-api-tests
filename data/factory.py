"""预订数据工厂（W3 D1）。

三条原则：
1. 每次调用返回全新对象——不共享可变状态，`-n 4` 并行不串数据。
2. 默认值唯一——lastname 带 uuid 后缀，重复跑、并行跑都不冲突。
3. 只造数据、不发请求——发请求与清理是 fixture 的职责（见 conftest）。

用法：
    payload = build_booking()                                       # 合法数据
    payload = build_booking(lastname="固定值")                       # 覆盖单字段
    payload = build_booking(bookingdates={"checkin": "2027-01-01"})  # 深合并
    payload = build_booking(validate=False, totalprice="abc")        # 故意造脏数据
"""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Any

from faker import Faker

from utils.merge import deep_merge

_fake = Faker()  # 模块级单例：Faker() 构造有开销，不要每个用例 new 一个
_DATE_FMT = "%Y-%m-%d"
_LEAD_DAYS = 30  # 默认入住日 = 今天 + 30 天，排掉"过去日期"这个额外变量
_NIGHTS = 2

REQUIRED = (
    "firstname",
    "lastname",
    "totalprice",
    "depositpaid",
    "bookingdates",
)


def unique_name(prefix: str = "Auto") -> str:
    """唯一名字：uuid4 十六进制取前 8 位（约 43 亿种）。

    单次跑几十条，碰撞概率 < 1e-6；若要跨天累积几十万条，改取全 hex。
    """
    return f"{prefix}{uuid.uuid4().hex[:8]}"


def _as_date(value: dt.date | str) -> dt.date:
    if isinstance(value, dt.date):
        return value
    return dt.datetime.strptime(value, _DATE_FMT).date()


def future_dates(
    checkin: dt.date | str | None = None,
    nights: int = _NIGHTS,
) -> dict[str, str]:
    """生成合法日期区间；checkin 传 str/date 都行，checkout 永远晚于 checkin。"""
    start = _as_date(checkin) if checkin else dt.date.today() + dt.timedelta(days=_LEAD_DAYS)
    if nights < 1:
        raise ValueError(f"nights 必须 >= 1，实际 {nights}")
    return {
        "checkin": start.strftime(_DATE_FMT),
        "checkout": (start + dt.timedelta(days=nights)).strftime(_DATE_FMT),
    }


def check_booking(payload: dict[str, Any]) -> None:
    """造数自检：数据不合法立刻报错，别把"我写错数据"当成"接口有 bug"。"""
    missing = [key for key in REQUIRED if payload.get(key) in (None, "")]
    if missing:
        raise ValueError(f"缺少必填字段：{missing}")

    price = payload["totalprice"]
    if isinstance(price, bool) or not isinstance(price, int):
        raise ValueError(f"totalprice 必须是 int，实际 {type(price).__name__}={price!r}")
    if price < 0:
        raise ValueError(f"totalprice 不能为负，实际 {price}")

    if not isinstance(payload["depositpaid"], bool):
        raise ValueError(f"depositpaid 必须是 bool，实际 {payload['depositpaid']!r}")

    dates = payload["bookingdates"]
    try:
        checkin, checkout = _as_date(dates["checkin"]), _as_date(dates["checkout"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"bookingdates 不合法：{dates!r}") from exc
    if checkout <= checkin:
        raise ValueError(f"checkout({checkout}) 必须晚于 checkin({checkin})")


def build_booking(*, validate: bool = True, **overrides: Any) -> dict[str, Any]:
    """造一份预订请求体。

    validate=False 用于负向用例：故意造缺字段/错类型的数据，
    此时工厂不自检，把"这份数据是坏的"当作被测输入。
    """
    payload = {
        "firstname": _fake.first_name(),
        "lastname": unique_name(),
        "totalprice": _fake.random_int(min=50, max=999),
        "depositpaid": _fake.boolean(),
        "bookingdates": future_dates(),
        "additionalneeds": _fake.random_element(("Breakfast", "Late checkout", "None")),
    }
    payload = deep_merge(payload, overrides)
    if validate:
        check_booking(payload)
    return payload
