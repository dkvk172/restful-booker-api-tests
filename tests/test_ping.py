import pytest

from api.ping_api import PingAPI
from utils.assertions import expect_status


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.endpoint("GET /ping")
def test_ping(config, logger):
    resp = PingAPI(config, logger).ping()
    expect_status(resp, 201, "ping")
