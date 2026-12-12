
MASK = '***'
MASKED_HEADERS = {"cookie", "authorization", "x-api-key", "proxy-authorization"}

def build_curl(method, url, *, headers=None, body=None, limit=500):
    parts = [f"curl -X {method.upper()} '{url}'"]

    for name in sorted(headers or {}):
        value = MASK if name.lower() in MASKED_HEADERS else str(headers[name])
        parts.append(f"-H '{name}: {value}'")

    if body:
        parts.append(f"--data-raw '{_escape(_truncate(_to_text(body), limit))}'")

    return " \\\n ".join(parts)

def _to_text(body) -> str:
    if isinstance(body, (bytes, bytearray)):
        return bytes(body).decode("utf-8", errors="replace")
    return str(body)


def _truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "..."


def _escape(text: str) -> str:
    return text.replace("'", "'\\''")

def mask_headers(headers: dict) -> dict:
    return {
        name: (MASK if name.lower() in MASKED_HEADERS else value)
        for name, value in headers.items()
    }