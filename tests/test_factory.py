import pytest

from data.factory import build_booking

pytestmark = pytest.mark.unit


def test_payload_has_required_fields():
    payload = build_booking()

    assert "firstname" in payload
    assert "lastname" in payload
    assert "bookingdates" in payload


def test_unique_name_1000_times():
    lastnames = {build_booking()["lastname"] for _ in range(1000)}
    assert len(lastnames) == 1000


def test_invalid_dates_rejected():
    with pytest.raises(ValueError, match="必须晚于"):
        build_booking(bookingdates={"checkin": "2027-05-01", "checkout": "2027-04-01"})


def test_validate_false_allows_bad_data():
    """validate=False 时工厂不自检，故意造的脏数据应原样返回、不抛错。"""
    payload = build_booking(validate=False, totalprice="111abc")
    assert payload["totalprice"] == "111abc"
