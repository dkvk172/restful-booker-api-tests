import pytest

from data.factory import build_booking
from utils.assertions import expect_status
from utils.data_loader import build_payload, get_path, load_cases, parametrize_cases

CASES = load_cases("booking_cases")


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
@pytest.mark.parametrize("case", parametrize_cases(CASES))
def test_create_booking_negative(case, booking_api, booking_payload, cleanup):
    payload = build_payload(booking_payload, case)
    resp = booking_api.create(payload)

    content_type = resp.headers.get("Content-Type") or ""
    if resp.status_code == 200 and content_type.startswith("application/json"):
        booking_id = resp.json().get("bookingid")
        if booking_id:
            cleanup.add_booking(booking_id, case["id"])

    expected_status = case["expected"]["status"]
    assert resp.status_code == expected_status, (
        f"{case['id']} 期望 {expected_status}，实际 {resp.status_code}，body={resp.text[:300]}"
    )

    for path, value in (case.get("expected_body") or {}).items():
        assert get_path(resp.json(), path) == value, (
            f"{case['id']} 字段 {path} 期望 {value}，实际 {resp.text[:300]}"
        )


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
@pytest.mark.xfail(strict=True, reason="null 被当成存在、校验后返回 500；应 400，DEF-001")
def test_create_with_null_totalprice(booking_api, cleanup):
    payload = build_booking(validate=False, totalprice=None)
    resp = booking_api.create(payload)
    if resp.status_code == 200:
        cleanup.add_booking(resp.json()["bookingid"], "POST-022-null-totalprice")
    expect_status(resp, 400, "totalprice=null")
