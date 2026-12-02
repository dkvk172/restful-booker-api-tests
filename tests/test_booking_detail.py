from urllib.parse import parse_qs
from xml.etree import ElementTree

import pytest

from utils.assertions import expect_status

def _xml_root(resp):
    expect_status(resp, 200, "详情 XML")
    return ElementTree.fromstring(resp.text)


@pytest.mark.negative
@pytest.mark.endpoint("GET /booking/{id}")
def test_detail_not_found(booking_api):
    resp = booking_api.get("999999")
    expect_status(resp, 404, "不存在的预订")
    assert resp.text.strip() == "Not Found"


@pytest.mark.negative
@pytest.mark.endpoint("GET /booking/{id}")
def test_detail_non_numeric_id(booking_api):
    resp = booking_api.get("abc")
    expect_status(resp, 404, "非法 id")
    assert resp.text.strip() == "Not Found"


@pytest.mark.negative
@pytest.mark.endpoint("GET /booking/{id}")
@pytest.mark.parametrize("bad_id", [0, -1], ids=["zero", "negative"])
def test_detail_out_of_range_id(booking_api, bad_id):
    resp = booking_api.get(bad_id)
    expect_status(resp, 404, f"id={bad_id}")
    assert resp.text.strip() == "Not Found"


@pytest.mark.negative
@pytest.mark.endpoint("GET /booking/{id}")
def test_detail_suffix_id_parsed_as_int(booking_api, create_booking, booking_payload):
    """parseInt('133abc') = 133，所以带后缀的 id 会命中真实记录。"""
    resp = booking_api.get(f"{create_booking}abc")
    expect_status(resp, 200, "id 带后缀")
    assert resp.json()["firstname"] == booking_payload["firstname"]


@pytest.mark.contract
@pytest.mark.endpoint("GET /booking/{id}")
def test_detail_accept_xml_body(booking_api, create_booking, booking_payload):
    resp = booking_api.get(create_booking, accept="application/xml")
    assert resp.status_code == 200
    root = _xml_root(resp)
    assert root.tag == "booking"
    assert root.findtext("firstname") == booking_payload["firstname"]
    assert root.find("bookingdates/checkin") is not None


@pytest.mark.contract
@pytest.mark.endpoint("GET /booking/{id}")
@pytest.mark.xfail(strict=True, reason="XML 响应 Content-Type 为 text/html，DEF-015")
def test_detail_accept_xml_content_type(booking_api, create_booking):
    resp = booking_api.get(create_booking, accept="application/xml")
    assert resp.headers.get("Content-Type", "").startswith("application/xml"), (
        f"实际 Content-Type={resp.headers.get('Content-Type')}"
    )


@pytest.mark.contract
@pytest.mark.endpoint("GET /booking/{id}")
def test_detail_invalid_accept(booking_api, create_booking):
    """SUT 契约现状是 418；应然 406，已记入 DEF-006 同类问题。"""
    resp = booking_api.get(create_booking, accept="text/plain")
    expect_status(resp, 418, "非法 Accept")
    assert resp.text.strip() == "I'm a Teapot"


@pytest.mark.contract
@pytest.mark.endpoint("GET /booking/{id}")
@pytest.mark.xfail(strict=True, reason="urlencoded 分支 formurlencoded 未定义，200 + 错误字符串；DEF-014")
def test_detail_accept_urlencoded(booking_api, create_booking, booking_payload):
    resp = booking_api.get(create_booking, accept="application/x-www-form-urlencoded")
    expect_status(resp, 200, "urlencoded 响应")
    form = parse_qs(resp.text)
    assert form.get("firstname") == [booking_payload["firstname"]], (
        f"实际 body={resp.text[:120]}"
    )