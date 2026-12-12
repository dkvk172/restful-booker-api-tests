import pytest
from utils.config_loader import resolve_env, apply_env_overrides, validate_config, _read, load_config

pytestmark = pytest.mark.unit


def test_resolve_env_priority(monkeypatch):
    monkeypatch.setenv("BOOKER_ENV", "staging")
    assert resolve_env("local") == ("local","--env")      # 命令行优先
    assert resolve_env(None) == ("staging", "BOOKER_ENV")       # 环境变量次之
    monkeypatch.delenv("BOOKER_ENV")
    assert resolve_env(None) == ("local", "default")         # 都没有 → 默认

def test_resolve_env_ignores_blank(monkeypatch):
    monkeypatch.setenv("BOOKER_ENV", "   ")
    assert resolve_env(None) == ("local", "default")

def test_env_override_base_url():
    cfg = {"base_url": "http://a", "auth": {}}
    result = apply_env_overrides(cfg, {"BOOKER_BASE_URL": "http://x:9"})
    assert result["base_url"] == "http://x:9"

def test_env_override_nested_field_preserves_siblings():
    cfg = {"base_url": "http://a", "auth": {"username": "admin", "password": "old"}}
    result = apply_env_overrides(cfg, {"BOOKER_PASSWORD": "new"})
    assert result["auth"]["password"] == "new"
    assert result["auth"]["username"] == "admin"

def test_env_override_blank_string_ignored():
    cfg = {"base_url": "http://a", "auth": {"password": "old"}}
    result = apply_env_overrides(cfg, {"BOOKER_PASSWORD": " "})
    assert result["auth"]["password"] == "old"


@pytest.mark.unit
def test_env_override_timeout_coerced_to_int():
    cfg = {"base_url": "http://a", "timeout": 10}
    result = apply_env_overrides(cfg, {"BOOKER_TIMEOUT": "3"})
    assert isinstance(result["timeout"], int)
    assert result["timeout"] == 3


def test_env_override_invalid_timeout_raises():
    cfg = {"timeout": 10}
    with pytest.raises(ValueError, match="BOOKER_TIMEOUT"):
        apply_env_overrides(cfg, {"BOOKER_TIMEOUT": "abc"})


def test_env_override_does_not_mutate_input():
    cfg = {"base_url": "http://a", "auth": {"password": "p"}}
    apply_env_overrides(cfg, {"BOOKER_PASSWORD": "new"})
    assert cfg["auth"]["password"] == "p"          # 入参未被修改

def test_validate_rejects_missing_auth():
    with pytest.raises(ValueError, match="auth"):
        validate_config({"base_url": "http://a", "timeout": 10})

def test_validate_rejects_blank_username():
    with pytest.raises(ValueError, match="auth.username"):
        validate_config({"base_url": "http://a", "timeout": 10,
                         "auth": {"username": "", "password": "p"}})

def test_validate_rejects_zero_timeout():
    with pytest.raises(ValueError, match="timeout"):
        validate_config({"base_url": "http://a", "timeout": 0,
                         "auth": {"username": "u", "password": "p"}})

def test_read_bad_yaml_raises_readable_error(tmp_path):
    """坏 YAML 解析失败：抛 ValueError，且消息里带文件名，便于定位。"""
    bad = tmp_path / "settings.yaml"
    bad.write_text("auth: [unclosed\n", encoding="utf-8")   # 故意写坏

    with pytest.raises(ValueError, match="settings.yaml"):
        _read(bad)

def test_load_config_staging_merges_base():
    cfg = load_config("staging")
    assert cfg["timeout"] == 20                 # staging 覆盖
    assert cfg["auth"]["password"] == "password123"  # base 继承（深合并）

def test_load_config_unknown_env_lists_available():
    with pytest.raises(ValueError, match="local"):
        load_config("qa")

def test_load_config_rejects_path_traversal():
    with pytest.raises(ValueError, match="非法"):
        load_config("../settings")