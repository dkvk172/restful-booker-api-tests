import allure
import requests

from utils import trace
from utils.curl import build_curl, mask_headers

_NOISE_HEADERS = {"user-agent", "accept-encoding", "connection", "content-length"}


class BaseAPI:
    def __init__(self, config, logger):
        self.base_url = config["base_url"]
        self.timeout = config.get("timeout", 10)
        self.session = requests.Session()
        self.log = logger

    def _request(self, method, path, token=None, **kwargs):
        url = f"{self.base_url}{path}"

        headers = dict(kwargs.pop("headers", {}))
        if token:
            headers["Cookie"] = f"token={token}"

        with allure.step(f"{method} {path}"):
            prepared = self.session.prepare_request(
                requests.Request(method, url, headers=headers, **kwargs)
            )

            curl = build_curl(
                method,
                prepared.url,
                headers={
                    k: v for k, v in prepared.headers.items() if k.lower() not in _NOISE_HEADERS
                },
                body=prepared.body,
            )
            allure.attach(curl, name="curl", attachment_type=allure.attachment_type.TEXT)

            try:
                resp = self.session.send(prepared, timeout=self.timeout)
            except requests.RequestException:
                trace.record(method, prepared.url, "ERR", curl)
                self.log.error(f"{method} {prepared.url} 发送失败\n复现:\n{curl}")
                raise

            elapsed_ms = int(resp.elapsed.total_seconds() * 1000)
            setattr(resp, "curl", curl)
            setattr(resp, "elapsed_ms", elapsed_ms)
            trace.record(method, prepared.url, resp.status_code, curl, elapsed_ms)

            allure.attach(
                f"status={resp.status_code}\n{resp.text[:2000]}",
                name=f"response {resp.status_code}",
                attachment_type=allure.attachment_type.TEXT,
            )

            self.log.info(f"{method} {prepared.url} -> {resp.status_code} {elapsed_ms}ms")
            self.log.debug(f"request body={prepared.body!r}")
            self.log.debug(f"response body={resp.text[:500]}")
            self.log.debug(f"request headers={mask_headers(headers)}")

        return resp
