"""失败信息测试：不连服务，验证断言组件拼出来的上下文。"""
from types import SimpleNamespace

import pytest

from utils.assertions import expect_schema, expect_status

pytestmark = pytest.mark.unit


class FakeResp:
    """最小化的 Response 替身：只实现断言用到的属性。"""

    def __init__(self, status=404, curl=None, elapsed_ms=12):
        self.status_code = status
        self.url = "http://x/booking/1"
        self.request = SimpleNamespace(method="GET")
        self.text = "Not Found"
        if curl is not None:
            self.curl = curl
        if elapsed_ms is not None:
            self.elapsed_ms = elapsed_ms


def test_expect_status_failure_includes_curl():
    resp = FakeResp(curl="curl -X GET 'http://x/booking/1'")

    with pytest.raises(AssertionError) as excinfo:
        expect_status(resp, 200, "查询预订")

    msg = str(excinfo.value)
    assert "查询预订" in msg
    assert "期望 200，实际 404" in msg
    assert "GET http://x/booking/1" in msg
    assert "curl -X GET" in msg


def test_expect_status_without_curl_does_not_crash():
    resp = FakeResp()          # 刻意不设 curl 属性

    with pytest.raises(AssertionError) as excinfo:
        expect_status(resp, 200)

    msg = str(excinfo.value)
    assert "GET http://x/booking/1" in msg
    assert "复现" not in msg


def test_expect_schema_appends_request_context():
    resp = FakeResp(status=200, curl="curl -X POST 'http://x/booking'")

    with pytest.raises(AssertionError) as excinfo:
        expect_schema({"firstname": 123}, "booking", "创建预订", resp=resp)

    msg = str(excinfo.value)
    assert "schema 'booking'" in msg
    assert "创建预订" in msg
    assert "curl -X POST" in msg