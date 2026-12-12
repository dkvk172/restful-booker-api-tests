import requests
from utils.curl import build_curl, mask_headers
from utils import trace

_NOISE_HEADERS = {"user-agent", "accept-encoding", "connection", "content-length"}

class BaseAPI:
    def __init__(self, config, logger):
        self.base_url = config['base_url']
        self.timeout = config.get('timeout', 10)
        self.session = requests.Session()
        self.log = logger

    def _request(self, method, path, token = None, **kwargs):
        url = f"{self.base_url}{path}"

        headers = dict(kwargs.pop('headers', {}))
        if token:
            headers['Cookie'] = f'token={token}'

        prepared = self.session.prepare_request(
            requests.Request(method, url, headers=headers, **kwargs)
        )

        curl = build_curl(
            method,
            prepared.url,
            headers={k: v for k, v in prepared.headers.items()
                     if k.lower() not in _NOISE_HEADERS},
            body=prepared.body,
        )

        try:
            resp = self.session.send(prepared, timeout=self.timeout)
        except requests.RequestException:
            trace.record(method, prepared.url, "ERR", curl)
            self.log.error(f"{method} {prepared.url} 发送失败\n复现:\n{curl}")
            raise

        resp.curl = curl
        resp.elapsed_ms = int(resp.elapsed.total_seconds() * 1000)
        trace.record(method, prepared.url, resp.status_code, curl, resp.elapsed_ms)

        self.log.info(f"{method} {prepared.url} -> {resp.status_code} {resp.elapsed_ms}ms")
        self.log.debug(f"request body={prepared.body!r}")
        self.log.debug(f"response body={resp.text[:500]}")
        self.log.debug(f"request headers={mask_headers(headers)}")

        return resp