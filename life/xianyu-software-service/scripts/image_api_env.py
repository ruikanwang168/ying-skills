#!/usr/bin/env python3
"""读写 xianyu-software-service 根目录的图像 API .env 凭据。"""

from __future__ import annotations

import json
import os
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ENV_PATH = SCRIPT_DIR.parent / ".env"
BASE_KEY = "XIANYU_IMAGE_API_BASE"
TOKEN_KEY = "XIANYU_IMAGE_API_KEY"


def env_path() -> Path:
    override = os.environ.get("XIANYU_IMAGE_ENV_FILE", "").strip()
    return Path(override).expanduser() if override else DEFAULT_ENV_PATH


def _decode_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return str(json.loads(value))
        except json.JSONDecodeError:
            pass
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1]
    return value


def read_env_credentials(path: Path | None = None) -> tuple[str, str]:
    target = path or env_path()
    if not target.is_file():
        return "", ""
    values = {}
    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, value = line.split("=", 1)
        values[key.strip()] = _decode_value(value)
    return (
        values.get(BASE_KEY, "").strip().rstrip("/"),
        values.get(TOKEN_KEY, "").strip(),
    )


def write_env_credentials(api_base: str, api_key: str, path: Path | None = None) -> Path:
    target = path or env_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    content = (
        f"{BASE_KEY}={json.dumps(api_base, ensure_ascii=False)}\n"
        f"{TOKEN_KEY}={json.dumps(api_key, ensure_ascii=False)}\n"
    )
    temporary = target.with_name(f"{target.name}.tmp")
    temporary.write_text(content, encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    os.replace(temporary, target)
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    return target


def credential_status(path: Path | None = None) -> tuple[bool, bool]:
    api_base, api_key = read_env_credentials(path)
    return bool(api_base), bool(api_key)


def delete_env_credentials(path: Path | None = None) -> None:
    target = path or env_path()
    if target.exists():
        target.unlink()
