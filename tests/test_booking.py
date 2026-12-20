import pytest

from utils.assertions import assert_schema, expect_schema, expect_status


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
def test_create_booking(booking_api, booking_payload, cleanup):
    resp = booking_api.create(booking_payload)
    expect_status(resp, 200, "创建预订")
    cleanup.add_booking(resp.json()["bookingid"], "TC-BOOK-POST-001")
    assert_schema(resp.json(), "booking_created", "创建预订")
    assert resp.json()["booking"]["firstname"] == booking_payload["firstname"]


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("GET /booking/{id}")
def test_get_booking(booking_api, booking_payload, create_booking):
    resp = booking_api.get(create_booking)
    expect_status(resp, 200, "查询预定")
    assert_schema(resp.json(), "booking", "查询预定")
    assert resp.json()["lastname"] == booking_payload["lastname"]


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("PUT /booking/{id}")
def test_update_booking(booking_api, booking_payload, create_booking, token):
    booking_payload["firstname"] = "Updated"
    resp = booking_api.update(create_booking, booking_payload, token)
    expect_status(resp, 200, "查询预定")
    assert_schema(resp.json(), "booking", "查询预定")
    assert booking_api.get(create_booking).json()["firstname"] == "Updated"


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("PUT /booking/{id}")
def test_update_booking_no_auth(booking_api, booking_payload, create_booking):
    booking_payload["firstname"] = "Updated"
    resp = booking_api.update(create_booking, booking_payload)
    expect_status(resp, 403, "无 token 更新")
    assert booking_api.get(create_booking).json()["firstname"] == "Jim"


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("DELETE /booking/{id}")
def test_delete_booking(booking_api, create_booking, token):
    resp = booking_api.delete(create_booking, token)
    expect_status(resp, 201, "删除成功")
    check = booking_api.get(create_booking)
    assert check.status_code == 404


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("DELETE /booking/{id}")
def test_delete_booking_no_auth(booking_api, create_booking):
    resp = booking_api.delete(create_booking)
    expect_status(resp, 403, "无 token 更新")


@pytest.mark.contract
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
def test_create_booking_text_xml(booking_api, xml_booking_payload, cleanup):
    resp = booking_api.create(body=xml_booking_payload, content_type="text/xml")
    expect_status(resp, 200, "text/xml 创建预订")

    data = resp.json()
    cleanup.add_booking(data["bookingid"], "TC-BOOK-POST-012")
    expect_schema(data, "booking_created", "text/xml 创建预订")
    assert data["booking"]["firstname"] == "Jim"
    # XML 里是字符串 "111"/"true"，服务端应转成 int/bool——这正是要验的
    assert data["booking"]["totalprice"] == 111
    assert data["booking"]["depositpaid"] is True


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
def test_create_booking_malformed_json(booking_api):
    resp = booking_api.create(body='{"firstname": "Jim",', content_type="application/json")
    expect_status(resp, 400, "非法 JSON 创建预订")
    assert "bookingid" not in resp.text


@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
@pytest.mark.xfail(strict=True, reason="非法日期，应返回400，实际返回200 DEF-002")
def test_create_booking_with_invalid_date(booking_api, booking_payload, cleanup):
    booking_payload["bookingdates"]["checkin"] = "2025-13-41"
    resp = booking_api.create(booking_payload)
    if resp.status_code == 200:
        cleanup.add_booking(resp.json()["bookingid"], "TC-BOOK-POST-008")
    assert resp.status_code == 400


@pytest.mark.regression
@pytest.mark.endpoint("PUT /booking/{id}")
@pytest.mark.xfail(strict=True, reason="checkin晚于checkout，应返回400，实际返回200 DEF-003")
def test_update_booking_with_invalid_checkin(booking_api, booking_payload, create_booking, token):
    booking_payload["bookingdates"]["checkin"] = "2026-03-01"
    resp = booking_api.update(create_booking, booking_payload, token)
    assert resp.status_code == 400
