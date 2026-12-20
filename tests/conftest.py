import os
import pathlib
import platform

import allure
import pytest
import requests
import yaml

from api.auth_api import AuthAPI
from api.booking_api import BookingAPI
from data.factory import build_booking
from utils import trace
from utils.assertions import assert_schema, expect_status
from utils.cleanup import CleanupRegistry
from utils.config_loader import (
    OVERRIDES,
    apply_env_overrides,
    load_config,
    resolve_env,
    validate_config,
)
from utils.logger import get_logger


@pytest.fixture(autouse=True)
def _http_trace():
    trace.reset()
    yield


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if call.when == "call":
        item.rep_call = report
    if report.failed:
        text = trace.format_report()
        if text:
            report.sections.append((f"最近请求（{report.when}）", text))
    return report


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default=None,
        metavar="ENV",
        help="运行环境，对应 config/<ENV>.yaml；未指定时读 BOOKER_ENV，再退回 local",
    )


def pytest_configure(config):
    env, source = resolve_env(config.getoption("--env"))
    try:
        cfg = apply_env_overrides(load_config(env))
        validate_config(cfg)
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from exc

    config.booker_env = env
    config.booker_source = source
    config.booker_cfg = cfg
    config.booker_overrides = sorted(
        name for name in (*OVERRIDES, "BOOKER_TIMEOUT") if (os.environ.get(name) or "").strip()
    )


def pytest_report_header(config):
    cfg = getattr(config, "booker_cfg", {})
    overrides = getattr(config, "booker_overrides", [])
    parts = [
        f"booker: env={getattr(config, 'booker_env', '?')}",
        f"(source={getattr(config, 'booker_source', '?')})",
        f"base_url={cfg.get('base_url', '?')}",
        f"timeout={cfg.get('timeout', '?')}",
    ]
    if overrides:
        parts.append(f"overrides: {', '.join(overrides)}")

    return " ".join(parts)


@pytest.fixture
def xml_booking_payload():
    path = pathlib.Path(__file__).parent.parent / "data" / "booking.xml"
    return path.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def service_ready(request):
    url = f"{request.config.booker_cfg['base_url']}/ping"
    try:
        resp = requests.get(url, timeout=3)
    except requests.RequestException:
        pytest.exit(
            f"被测服务未启动：{url}\n"
            "请先在另一个终端运行：cd restful-booker/restful-booker && npm start",
            returncode=1,
        )
    assert resp.status_code == 201, f"/ping 期望 201，实际 {resp.status_code}"


@pytest.fixture
def make_booking(booking_api, cleanup):
    """按需造预订，测试结束统一删除；返回 {id, payload} 便于断言。"""

    def _make(**overrides):
        payload = build_booking(**overrides)
        resp = booking_api.create(payload)
        assert resp.status_code == 200, resp.text
        booking_id = resp.json()["bookingid"]
        cleanup.add_booking(booking_id, "fixture:make_booking")
        return {"id": booking_id, "payload": payload}

    return _make


@pytest.fixture(scope="session")
def config(request, service_ready):
    return request.config.booker_cfg


@pytest.fixture(scope="session")
def logger():
    return get_logger()


@pytest.fixture(scope="session")
def token(config, logger):
    resp = AuthAPI(config, logger).login(config["auth"]["username"], config["auth"]["password"])
    expect_status(resp, 200, "成功登录")
    assert_schema(resp.json(), "auth_token", "成功登录")
    return resp.json()["token"]


@pytest.fixture
def booking_api(config, logger):
    return BookingAPI(config, logger)


@pytest.fixture
def cleanup(booking_api, token, logger):
    registry = CleanupRegistry(booking_api, token, logger)
    yield registry
    registry.run()
    # teardown：无论测试成败都执行


@pytest.fixture
def booking_payload():
    path = pathlib.Path(__file__).parent.parent / "data" / "booking.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture
def create_booking(booking_api, booking_payload, cleanup):
    resp = booking_api.create(booking_payload)
    expect_status(resp, 200, "fixture: create_booking")
    booking_id = resp.json()["bookingid"]
    cleanup.add_booking(booking_id, "fixture:create_booking")
    return booking_id


def pytest_sessionfinish(session, exitstatus):
    alluredir = session.config.getoption("--alluredir", None)
    if not alluredir or hasattr(session.config, "workerinput"):
        return  # 只让主进程写，避免 -n 4 时写 4 份

    cfg = getattr(session.config, "booker_cfg", {})
    lines = [
        f"env={getattr(session.config, 'booker_env', '?')}",
        f"base_url={cfg.get('base_url', '?')}",
        f"timeout={cfg.get('timeout', '?')}",
        f"python={platform.python_version()}",
        f"pytest={pytest.__version__}",
    ]
    path = pathlib.Path(alluredir)
    path.mkdir(parents=True, exist_ok=True)
    (path / "environment.properties").write_text("\n".join(lines), encoding="utf-8")


@pytest.fixture(autouse=True)
def _allure_failure_context(request):
    yield
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        text = trace.format_report()
        if text:
            allure.attach(
                text,
                name="最近请求 curl",
                attachment_type=allure.attachment_type.TEXT,
            )
