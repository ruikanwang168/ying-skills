#!/usr/bin/env python3
"""
闲鱼主图 — 大模型生图（MiniMax API）

密钥读取顺序（任一即可）：
  1) 环境变量 XIANYU_MINIMAX_API_KEY 或 MINIMAX_API_KEY
  2) 与本脚本同目录的 .minimax_api_key 文件（仅一行 Token，已加入仓库 .gitignore，勿提交）

可选：
  XIANYU_IMAGE_MODEL   默认 image-01

用法：
  export XIANYU_MINIMAX_API_KEY="sk-..."
  python3 大模型主图.py "800x800 正方形电商主图，..."
  python3 大模型主图.py -f 主图提示词.txt -o 主图-大模型.png
  python3 大模型主图.py -f 主图提示词.txt -o 主图-大模型.png \\
      --product-dir "../../闲鱼商品/2026/03/21/商品名"   # 推荐：每商品目录仅允许成功生图一次
  python3 大模型主图.py --url-only -f 主图提示词.txt   # 只打印图片 URL，不下载
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import random
import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_HOST = "api.minimaxi.com"
API_PATH = "/v1/image_generation"

# 放在商品目录下：存在则表示该商品已成功完成过一次大模型生图（勿删，除非用户确认要重做）
LLM_ONCE_LOCK = ".xianyu_llm_main_image.done"

FIELD_PATTERNS = {
    "TITLE": re.compile(r"^TITLE\s*:\s*(.+)$", re.MULTILINE),
    "LOCALITY": re.compile(r"^LOCALITY\s*:\s*(.+)$", re.MULTILINE),
    "TARGET": re.compile(r"^TARGET\s*:\s*(.+)$", re.MULTILINE),
    "TRUST": re.compile(r"^TRUST\s*:\s*(.+)$", re.MULTILINE),
    "CTA": re.compile(r"^CTA\s*:\s*(.+)$", re.MULTILINE),
}


def parse_required_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for k, pat in FIELD_PATTERNS.items():
        m = pat.search(text or "")
        if m:
            fields[k] = (m.group(1) or "").strip()
    return fields


def _load_fenge_english_prompts() -> list[str]:
    """
    从 xianyu/references/大模型生图风格.md 中提取 5 条英文风格 prompt。
    只取形如：以 A modern commercial advertisement poster 开头、以 --ar 1:1 结尾的块。
    """
    style_path = Path(__file__).resolve().parent.parent / "references" / "大模型生图风格.md"
    if not style_path.is_file():
        return []

    text = style_path.read_text(encoding="utf-8", errors="ignore")
    prompts = re.findall(
        r"(A modern commercial advertisement poster.*?--ar 1:1)",
        text,
        flags=re.DOTALL,
    )

    cleaned: list[str] = []
    for p in prompts:
        s = " ".join((p or "").split())
        if s:
            cleaned.append(s)
    return cleaned


def build_poster_prompt(fields: dict[str, str]) -> str:
    """生成纯底图提示词——不包含任何文字要求，文字由合成脚本叠加。"""
    styles = _load_fenge_english_prompts()
    if styles:
        idx = random.randrange(len(styles))
        style_prompt = styles[idx]
        print(f"poster: 随机选择 fenge 风格 #{idx + 1}", file=sys.stderr)
    else:
        style_prompt = (
            "A modern commercial advertisement poster, flat vector illustration style, corporate tech art. "
            "Clean lines, simple cel shading, vibrant accent colors, clean UI/UX aesthetic, high resolution. --ar 1:1"
        )

    return (
        "生成一张 800x800 正方形插画海报底图，作为电商主图背景。\n"
        "画面风格参考：\n"
        f"{style_prompt}\n"
        "要求：\n"
        "1) 画面只包含背景插画/色块/装饰图形，禁止出现任何文字（中文/英文/数字均不允许）。\n"
        "2) 上方约 1/3 区域保持相对简洁（纯色或渐变色块），供后期叠加大标题文字。\n"
        "3) 中间区域可有插画人物/办公场景/科技元素，但不要遮挡中心文案区。\n"
        "4) 下方约 1/4 区域同样保持简洁，供叠加底部信任背书文字。\n"
        "5) 禁止出现：价格、二维码、联系方式、平台名称（淘宝/拼多多/京东等）、电话/微信/QQ。\n"
        "6) 色彩鲜明饱和，具有电商海报质感。"
    )


def _api_key_file() -> Path:
    return Path(__file__).resolve().parent / ".minimax_api_key"


def get_api_key() -> str:
    key = (os.environ.get("XIANYU_MINIMAX_API_KEY") or os.environ.get("MINIMAX_API_KEY") or "").strip()
    if key:
        return key
    path = _api_key_file()
    if path.is_file():
        line = path.read_text(encoding="utf-8").strip().splitlines()
        if line:
            return line[0].strip()
    return ""


def get_model() -> str:
    return (os.environ.get("XIANYU_IMAGE_MODEL") or "image-01").strip()


def call_image_generation(api_key: str, model: str, user_prompt: str) -> dict:
    """调用 MiniMax /v1/image_generation 接口，返回完整响应 dict。"""
    payload = json.dumps(
        {
            "model": model,
            "prompt": user_prompt,
            "aspect_ratio": "1:1",
            "response_format": "url",
            "n": 1,
            "prompt_optimizer": False,
        },
        ensure_ascii=False,
    )
    ctx = ssl.create_default_context()
    conn = http.client.HTTPSConnection(API_HOST, context=ctx, timeout=600)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        conn.request("POST", API_PATH, payload.encode("utf-8"), headers)
        res = conn.getresponse()
        body = res.read().decode("utf-8")
        if res.status >= 400:
            raise RuntimeError(f"HTTP {res.status}: {body[:2000]}")
        return json.loads(body)
    finally:
        conn.close()


def extract_image_urls(data: dict) -> list[str]:
    """从 MiniMax 响应中提取图片 URL 列表。"""
    try:
        urls = data["data"]["image_urls"]
        return [u for u in (urls or []) if u]
    except (KeyError, TypeError):
        return []


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "xianyu-skill/1.0"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        dest.write_bytes(resp.read())


def _lock_path(product_dir: Path) -> Path:
    return product_dir / LLM_ONCE_LOCK


def assert_not_locked(product_dir: Path, force: bool) -> None:
    if force:
        return
    p = _lock_path(product_dir)
    if p.is_file():
        raise RuntimeError(
            f"该商品已使用过大模型生图（存在 {p}）。每商品仅允许一次；"
            "若用户明确要求重做，请加 --force"
        )


def write_lock(product_dir: Path, image_url: str) -> None:
    product_dir.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).isoformat()
    _lock_path(product_dir).write_text(
        f"generated_at_utc={ts}\n"
        f"image_url={image_url}\n",
        encoding="utf-8",
    )


def main() -> int:
    p = argparse.ArgumentParser(description="通过 MiniMax 大模型生成闲鱼主图并下载 PNG")
    p.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help="发给模型的详细生图提示词（与 -f 二选一）",
    )
    p.add_argument("-f", "--file", type=Path, help="从文件读取提示词（UTF-8）")
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("主图-大模型.png"),
        help="保存路径（默认 主图-大模型.png）",
    )
    p.add_argument(
        "--url-only",
        action="store_true",
        help="仅打印解析到的图片 URL，不下载",
    )
    p.add_argument(
        "--product-dir",
        type=Path,
        default=None,
        help="商品素材目录；若已存在 %s 则拒绝再次调用 API（除非 --force）" % LLM_ONCE_LOCK,
    )
    p.add_argument(
        "--force",
        action="store_true",
        help="忽略「每商品一次」锁，允许再次请求大模型（需用户明确要重做）",
    )
    args = p.parse_args()

    if args.product_dir is not None:
        try:
            assert_not_locked(args.product_dir.resolve(), args.force)
        except RuntimeError as e:
            print(f"错误：{e}", file=sys.stderr)
            return 2

    api_key = get_api_key()
    if not api_key:
        print(
            "错误：请设置环境变量 XIANYU_MINIMAX_API_KEY / MINIMAX_API_KEY，"
            f"或在 {_api_key_file()} 写入一行 Token（参考同目录 .minimax_api_key.example）",
            file=sys.stderr,
        )
        return 1

    raw_text: str
    if args.file:
        if not args.file.is_file():
            print(f"错误：文件不存在 {args.file}", file=sys.stderr)
            return 1
        raw_text = args.file.read_text(encoding="utf-8")
    elif args.prompt:
        raw_text = args.prompt.strip()
    else:
        p.print_help()
        print("\n错误：请提供提示词参数，或使用 -f 指定文件", file=sys.stderr)
        return 1

    if not raw_text or not raw_text.strip():
        print("错误：提示词为空", file=sys.stderr)
        return 1

    model = get_model()
    fields = parse_required_fields(raw_text)
    missing = [k for k in ["TITLE", "LOCALITY", "TARGET", "TRUST", "CTA"] if k not in fields or not fields[k].strip()]
    if missing:
        print(f"错误：缺少字段 {', '.join(missing)}，请检查提示词文件格式", file=sys.stderr)
        return 1

    user_prompt = build_poster_prompt(fields)

    print(f"请求模型: {model} …（可能较慢，请等待）", file=sys.stderr)
    try:
        data = call_image_generation(api_key, model, user_prompt)
    except json.JSONDecodeError as e:
        print(f"错误：响应不是合法 JSON: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"错误：网络请求失败: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1

    # 检查业务状态码
    base_resp = data.get("base_resp", {})
    status_code = base_resp.get("status_code", -1)
    status_msg = base_resp.get("status_msg", "")
    if status_code != 0:
        print(
            f"错误：MiniMax 接口返回失败 status_code={status_code} msg={status_msg}\n"
            f"完整响应：{json.dumps(data, ensure_ascii=False)[:1500]}",
            file=sys.stderr,
        )
        return 1

    urls = extract_image_urls(data)
    if not urls:
        print(
            "错误：响应中未找到图片 URL。\n"
            f"完整响应：{json.dumps(data, ensure_ascii=False)[:1500]}",
            file=sys.stderr,
        )
        return 1

    url = urls[0]
    print(url)

    if args.url_only:
        return 0

    try:
        download_file(url, args.output)
    except urllib.error.URLError as e:
        print(f"错误：下载失败: {e}", file=sys.stderr)
        return 1

    print(f"已保存: {args.output.resolve()}", file=sys.stderr)
    if args.product_dir is not None:
        write_lock(args.product_dir.resolve(), url)
        print(f"已写入单次锁: {_lock_path(args.product_dir.resolve())}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
