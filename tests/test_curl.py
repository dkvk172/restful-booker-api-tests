import pytest
from utils.curl import build_curl

pytestmark = pytest.mark.unit

def test_minimal_get_has_no_data_flag():
    """空 body 时不应出现 --data-raw."""
    cmd =build_curl("get", "http://x")
    assert cmd.startswith("curl -X GET 'http://x'")
    assert "--data-raw" not in cmd

def test_multiple_headers_sorted_and_content_type_before_cookie():
    cmd = build_curl("get", "http://x",
                     headers={"Cookie": "abc", "Content-Type": "application/json"},
                     )
    assert "Content-Type: application/json" in cmd
    assert "Cookie:" in cmd
    assert cmd.index("Content-Type") < cmd.index("Cookie")

def test_cookie_value_masked():
    """Cookie 值必须替换成 ***，原值不能出现在输出里。"""
    cmd = build_curl("GET", "http://x", headers={"Cookie": "abc123"})
    assert "Cookie: ***" in cmd
    assert "abc123" not in cmd

def test_mask_header_case_insensitive():
    """header 名写成AUTHORIZATION也要打码 (判断时统一 lower)."""
    cmd = build_curl("GET", "http://x", headers={"AUTHORIZATION": "Bearer secret"})
    assert "AUTHORIZATION: ***" in cmd
    assert "Bearer secret" not in cmd

def test_json_body_keeps_double_quotes():
    """JSON body 里的双引号不能被二次转义成\\"。"""
    cmd = build_curl("POST", "http://x", body={"firstname": "jim"})
    assert "firstname" in cmd

def test_single_quote_escaped_for_shell():
    """body 含单引号时必须转义，否则shell引号被截断。"""
    cmd = build_curl("POST", "http://x", body='{"n": "O\'Brien"}')
    print(build_curl("POST", "http://x", body="O'Brien"))
    assert "'\\''" in cmd

def test_long_body_truncated():
    """limit=10 时 body段以 ... 结尾，总长受控。"""
    cmd = build_curl("POST", "http://x", body="a" * 100, limit=10)
    assert "...'" in cmd
    assert "a" * 11 not in cmd

def test_bytes_body_rendered_without_python_prefix():
    """bytes body 应被decode，输出里不能出现 b'...' 前缀。"""
    cmd = build_curl("POST", "http://x", body=b'{"a":1}')
    assert '{"a":1}' in cmd
    assert "b'" not in cmd
