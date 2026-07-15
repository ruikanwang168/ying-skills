#!/usr/bin/env python3
"""调用本地 xianyu_spider，保存本次闲鱼搜索的原始样本。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEFAULT_API = "http://127.0.0.1:8000"


def request_json(url: str, method: str = "GET", timeout: int = 30) -> dict:
    request = Request(url, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def api_ready(api_base: str) -> bool:
    try:
        request_json(f"{api_base.rstrip('/')}/products?limit=1", timeout=2)
        return True
    except (OSError, RuntimeError, URLError, json.JSONDecodeError):
        return False


def find_spider_dir(explicit: str | None) -> Path | None:
    candidates = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    script_dir = Path(__file__).resolve().parent
    candidates.extend(
        [
            script_dir.parents[1] / "xianyu_spider",
            Path.cwd() / "xianyu_spider",
        ]
    )
    for candidate in candidates:
        if (candidate / "spider.py").is_file():
            return candidate.resolve()
    return None


def start_local_api(spider_dir: Path) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "spider.py"],
        cwd=spider_dir,
        stdout=None,
        stderr=None,
    )


def wait_for_api(api_base: str, process: subprocess.Popen, timeout: int) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"xianyu_spider 启动失败，退出码 {process.returncode}")
        if api_ready(api_base):
            return
        time.sleep(0.5)
    raise RuntimeError("xianyu_spider 启动超时")


def search(api_base: str, keyword: str, max_pages: int, category: str, timeout: int) -> dict:
    query = urlencode(
        {"keyword": keyword, "max_pages": max_pages, "category": category}
    )
    return request_json(
        f"{api_base.rstrip('/')}/search/?{query}", method="POST", timeout=timeout
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="通过本地 xianyu_spider 采集闲鱼公开搜索样本"
    )
    parser.add_argument("keywords", nargs="+", help="搜索关键词，可传多个")
    parser.add_argument("--max-pages", type=int, default=1, help="每个关键词页数")
    parser.add_argument("--category", default="软件服务调研")
    parser.add_argument("--api-base", default=DEFAULT_API)
    parser.add_argument("--spider-dir", help="xianyu_spider 目录")
    parser.add_argument("--output", required=True, help="输出 JSON 路径")
    parser.add_argument("--startup-timeout", type=int, default=20)
    parser.add_argument("--search-timeout", type=int, default=180)
    parser.add_argument(
        "--no-auto-start",
        action="store_true",
        help="API 未运行时不自动启动 xianyu_spider",
    )
    args = parser.parse_args()

    if args.max_pages < 1 or args.max_pages > 5:
        parser.error("--max-pages 必须在 1 到 5 之间")

    process = None
    if not api_ready(args.api_base):
        if args.no_auto_start:
            raise RuntimeError(f"未检测到本地 API: {args.api_base}")
        spider_dir = find_spider_dir(args.spider_dir)
        if not spider_dir:
            raise RuntimeError("未找到 xianyu_spider，请使用 --spider-dir 指定")
        process = start_local_api(spider_dir)
        wait_for_api(args.api_base, process, args.startup_timeout)

    captured_at = datetime.now().astimezone().isoformat(timespec="seconds")
    searches = []
    try:
        for keyword in args.keywords:
            result = search(
                args.api_base,
                keyword=keyword,
                max_pages=args.max_pages,
                category=args.category,
                timeout=args.search_timeout,
            )
            searches.append(result)
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

    payload = {
        "source": "xianyu_spider",
        "captured_at": captured_at,
        "keywords": args.keywords,
        "max_pages_per_keyword": args.max_pages,
        "searches": searches,
    }
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total = sum(len(item.get("items", [])) for item in searches)
    print(f"已保存 {total} 条本次搜索样本: {output.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, URLError) as exc:
        print(f"采集失败: {exc}", file=sys.stderr)
        raise SystemExit(1)
