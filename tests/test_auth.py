import pytest

from api.auth_api import AuthAPI
from utils.assertions import assert_schema, expect_status


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_success(config, token):
    assert token


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_wrong_username(config, logger):
    resp = AuthAPI(config, logger).login("wrong", "password123")
    expect_status(resp, 200, "登录错误")
    assert_schema(resp.json(), "auth_error", "登录错误")
    assert "token" not in resp.json()


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_wrong_password(config, logger):
    resp = AuthAPI(config, logger).login("admin", "wrong")
    expect_status(resp, 200, "登录错误")
    assert_schema(resp.json(), "auth_error", "登录错误")
    assert "token" not in resp.json()


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_with_empty(config, logger):
    resp = AuthAPI(config, logger).login("", "")
    expect_status(resp, 200, "登录错误")
    assert_schema(resp.json(), "auth_error", "登录错误")
    assert "token" not in resp.json()


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
def test_login_no_need_auth(booking_api, booking_payload, cleanup):
    resp = booking_api.create(booking_payload)
    expect_status(resp, 200, "无token创建预定")
    cleanup.add_booking(resp.json()["bookingid"], "TC-BOOK-POST-011")
    assert "bookingid" in resp.json()
