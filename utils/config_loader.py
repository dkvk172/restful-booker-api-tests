import copy
import os
import pathlib
import re
from collections.abc import Mapping

import yaml

from utils.merge import deep_merge

CONFIG_DIR = pathlib.Path(__file__).parent.parent / "config"
BASE_FILE = CONFIG_DIR / "settings.yaml"

ENV_VAR = "BOOKER_ENV"
DEFAULT_ENV = "local"

OVERRIDES = {
    "BOOKER_BASE_URL": ("base_url",),
    "BOOKER_USERNAME": ("auth", "username"),
    "BOOKER_PASSWORD": ("auth", "password"),
}


def _read(path: pathlib.Path) -> dict:
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"配置文件{path.name} 不是合法 YAML: {exc}") from None


def available_envs() -> list[str]:
    return sorted(p.stem for p in CONFIG_DIR.glob("*.yaml") if p.stem != BASE_FILE.stem)


def load_config(env: str = "local") -> dict:
    if not re.fullmatch(r"[a-z0-9_-]+", env):
        raise ValueError(f"非法环境名{env!r}, 只允许字母数字/_/-")

    env_file = CONFIG_DIR / f"{env}.yaml"
    if not env_file.exists():
        raise ValueError(f"未知环境{env!r}, 可用: {','.join(available_envs())}")

    merged = deep_merge(_read(BASE_FILE), _read(env_file))

    validate_config(merged)

    return merged


def resolve_env(cli_value: str | None = None) -> tuple[str, str]:
    """解析运行环境：命令行 > 环境变量 > 默认 local。"""
    if cli_value and cli_value.strip():
        return cli_value.strip().lower(), "--env"

    from_env = (os.environ.get(ENV_VAR) or "").strip()
    if from_env:
        return from_env.lower(), ENV_VAR

    return DEFAULT_ENV, "default"


def apply_env_overrides(cfg: dict, environ: Mapping[str, str] | None = None) -> dict:
    """用环境变量覆盖配置；空字符串视为“未设置”。不修改入参。"""
    env = os.environ if environ is None else environ
    merged = copy.deepcopy(cfg)

    for var, path in OVERRIDES.items():
        value = (env.get(var) or "").strip()
        if not value:
            continue
        target = merged
        for key in path[:-1]:
            target = target.setdefault(key, {})
        target[path[-1]] = value

    raw_timeout = (env.get("BOOKER_TIMEOUT") or "").strip()
    if raw_timeout:
        try:
            merged["timeout"] = int(raw_timeout)
        except ValueError:
            raise ValueError(f"BOOKER_TIMEOUT 必须是整数，实际 {raw_timeout!r}") from None

    merged["base_url"] = str(merged["base_url"]).rstrip("/")
    return merged


def validate_config(cfg: dict) -> None:
    if not cfg.get("base_url"):
        raise ValueError("配置缺少 base_url")
    if not str(cfg["base_url"]).startswith(("http://", "https://")):
        raise ValueError(f"base_url 必须是 http(s) 地址，实际 {cfg['base_url']!r}")
    timeout = cfg.get("timeout", 10)
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
        raise ValueError(f"timeout 必须是正整数，实际 {timeout!r}")

    auth = cfg.get("auth")
    if not isinstance(auth, dict):
        raise ValueError("配置缺少 auth 段 (需要 auth.username 与 auth.password)")
    for key in ("username", "password"):
        if not str(auth.get(key) or "").strip():
            raise ValueError(f"auth.{key} 不能为空")
