import pytest
from api.auth_api import AuthAPI
from utils.assertions import expect_status, assert_schema

@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_success(config, token):
    assert token

@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /auth")
def test_login_wrong_username(config, logger):
    resp = AuthAPI(config, logger).login("wrong","password123")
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
    resp = AuthAPI(config, logger).login("","")
    expect_status(resp, 200, "登录错误")
    assert_schema(resp.json(), "auth_error", "登录错误")
    assert "token" not in resp.json()

@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.endpoint("POST /booking")
def test_login_no_need_auth(config, logger, booking_api,booking_payload):
    resp = booking_api.create(booking_payload)
    assert resp.status_code == 200
    assert "bookingid" in resp.json()