#!/usr/bin/env python3
"""调用配置的 OpenAI 兼容图像 API 生成商品主图并保存为 PNG。"""

from __future__ import annotations

import argparse
import base64
import http.client
import io
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PIL import Image

from image_api_env import read_env_credentials


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_SETTINGS = SCRIPT_DIR.parent / "config" / "image-settings.json"
DEFAULT_TIMEOUT_SECONDS = 1800
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; xianyu-software-service/1.0)",
    "Accept": "application/json",
}


def load_settings(path: Path) -> dict:
    if not path.is_file():
        raise RuntimeError(f"未找到非敏感设置文件: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_credentials() -> tuple[str, str]:
    api_base = os.environ.get("XIANYU_IMAGE_API_BASE", "").strip().rstrip("/")
    api_key = os.environ.get("XIANYU_IMAGE_API_KEY", "").strip()
    if not api_base or not api_key:
        stored_base, stored_key = read_env_credentials()
        api_base = api_base or stored_base.rstrip("/")
        api_key = api_key or stored_key
    if not api_base:
        raise RuntimeError(
            "未配置图像 API 地址；请运行 scripts/configure_image_api.py --open-terminal"
        )
    if not api_key:
        raise RuntimeError(
            "未配置图像 API token；请运行 scripts/configure_image_api.py --open-terminal"
        )
    if not api_base.startswith("https://") and not api_base.startswith(
        ("http://127.0.0.1", "http://localhost")
    ):
        raise RuntimeError(".env 中的图像 API 地址必须使用 https://")
    return api_base, api_key


def build_endpoint(api_base: str) -> str:
    if api_base.endswith("/v1/images/generations"):
        return api_base
    return f"{api_base}/v1/images/generations"


def post_generation(settings: dict, api_base: str, api_key: str, prompt: str) -> dict:
    payload = {
        "model": settings.get("model", "gpt-image-2"),
        "prompt": prompt,
        "n": int(settings.get("n", 1)),
    }
    for key in ("size", "quality"):
        value = str(settings.get(key, "auto")).strip()
        if value and value.lower() != "auto":
            payload[key] = value
    request = Request(
        build_endpoint(api_base),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            **REQUEST_HEADERS,
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    timeout = int(settings.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS))
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        detail = detail.replace(api_key, "[REDACTED]").replace(
            api_base, "[API_BASE_REDACTED]"
        )
        raise RuntimeError(f"图像 API 返回 HTTP {exc.code}: {detail[:1000]}") from exc
    except (URLError, http.client.HTTPException, TimeoutError, ConnectionError) as exc:
        raise RuntimeError("无法访问图像 API，请检查网络和 .env 配置") from exc


def download_url(url: str, timeout: int) -> bytes:
    request = Request(url, headers=REQUEST_HEADERS)
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def extract_image_bytes(response: dict, timeout: int) -> bytes:
    data = response.get("data")
    if not isinstance(data, list) or not data:
        raise RuntimeError("图像 API 响应中没有 data 数组")
    item = data[0]
    if not isinstance(item, dict):
        raise RuntimeError("图像 API 响应的 data[0] 格式错误")

    encoded = item.get("b64_json") or item.get("base64")
    if encoded:
        try:
            return base64.b64decode(encoded)
        except Exception as exc:
            raise RuntimeError("图像 API 返回的 base64 无法解码") from exc

    url = item.get("url")
    if isinstance(url, str) and url.startswith("data:image/"):
        try:
            return base64.b64decode(url.split(",", 1)[1])
        except Exception as exc:
            raise RuntimeError("图像 API 返回的 data URL 无法解码") from exc
    if isinstance(url, str) and url.startswith(("http://", "https://")):
        return download_url(url, timeout)

    raise RuntimeError("图像 API 响应中无 b64_json 或可下载的 url")


def parse_size(value: str) -> tuple[int, int]:
    try:
        width, height = value.lower().split("x", 1)
        width, height = int(width), int(height)
    except Exception as exc:
        raise RuntimeError(f"无效的 output_size: {value}") from exc
    if width <= 0 or height <= 0:
        raise RuntimeError(f"无效的 output_size: {value}")
    return width, height


def save_png(image_bytes: bytes, output: Path, output_size: str) -> None:
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as exc:
        raise RuntimeError("接口返回的内容不是可识别图片") from exc
    target = parse_size(output_size)
    if image.size != target:
        image = image.resize(target, Image.Resampling.LANCZOS)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", optimize=True)


def read_prompt(args: argparse.Namespace) -> str:
    if args.prompt and args.prompt_file:
        raise RuntimeError("--prompt 和 --prompt-file 只能使用一个")
    if args.prompt:
        return args.prompt.strip()
    if args.prompt_file:
        return Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    raise RuntimeError("请通过 --prompt、--prompt-file 或标准输入提供提示词")


def main() -> int:
    parser = argparse.ArgumentParser(description="调用配置的 API 生成闲鱼商品主图")
    parser.add_argument("--prompt")
    parser.add_argument("--prompt-file")
    parser.add_argument("--output", required=True)
    parser.add_argument("--settings", default=str(DEFAULT_SETTINGS))
    parser.add_argument(
        "--timeout",
        type=int,
        help="本次请求的超时秒数；未提供时使用 image-settings.json",
    )
    args = parser.parse_args()

    prompt = read_prompt(args)
    if not prompt:
        raise RuntimeError("提示词不能为空")
    settings = load_settings(Path(args.settings).expanduser())
    timeout = (
        args.timeout
        if args.timeout is not None
        else int(settings.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS))
    )
    if timeout <= 0:
        raise RuntimeError("超时秒数必须大于 0")
    settings["timeout_seconds"] = timeout
    api_base, api_key = load_credentials()
    response = post_generation(settings, api_base, api_key, prompt)
    image_bytes = extract_image_bytes(response, timeout=timeout)
    output = Path(args.output).expanduser()
    save_png(image_bytes, output, str(settings.get("output_size", "1080x1080")))
    print(f"已生成主图: {output.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"生图失败: {exc}", file=sys.stderr)
        raise SystemExit(1)
