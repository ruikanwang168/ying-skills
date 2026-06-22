#!/usr/bin/env python3
"""Download Xianyu image candidates from a JSON manifest.

Manifest format:
[
  {
    "filename": "01-素材图",
    "url": "https://example.com/a.jpg",
    "source_page": "https://example.com/post/1",
    "notes": "黑色头戴特写"
  }
]
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)

EXT_BY_CONTENT_TYPE = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/avif": ".avif",
}

NORMALIZE_TO_JPG = {".avif", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download image candidates for xianyu-dz.")
    parser.add_argument("--manifest", required=True, help="Path to JSON manifest.")
    parser.add_argument("--output-dir", required=True, help="Directory to save images.")
    parser.add_argument(
        "--report",
        required=True,
        help="Markdown report path, usually 图片候选清单.md",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="Per-request timeout in seconds.",
    )
    parser.add_argument(
        "--min-local",
        type=int,
        default=40,
        help="Recommended minimum downloaded images.",
    )
    return parser.parse_args()


def load_manifest(path: Path) -> list[dict]:
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise SystemExit(f"manifest not found: {path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"manifest is not valid JSON: {exc}")

    if not isinstance(data, list):
        raise SystemExit("manifest root must be a JSON array")
    return data


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "-", name).strip()
    return cleaned or "image"


def extension_from_url(url: str) -> str:
    path = urllib.parse.urlparse(url).path
    suffix = Path(path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}:
        return ".jpg" if suffix == ".jpeg" else suffix
    guessed, _ = mimetypes.guess_type(path)
    if guessed and guessed in EXT_BY_CONTENT_TYPE:
        return EXT_BY_CONTENT_TYPE[guessed]
    return ""


def request_url(url: str, timeout: int) -> tuple[bytes, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(), response.headers.get_content_type()


def curl_fallback(url: str, timeout: int) -> tuple[bytes, str]:
    command = [
        "curl",
        "-L",
        "--fail",
        "--silent",
        "--show-error",
        "--max-time",
        str(timeout),
        "-A",
        USER_AGENT,
        url,
    ]
    result = subprocess.run(command, capture_output=True, check=True)
    return result.stdout, ""


def normalize_image(file_path: Path) -> tuple[Path, str]:
    suffix = file_path.suffix.lower()
    if suffix not in NORMALIZE_TO_JPG:
        return file_path, "-"

    normalized_path = file_path.with_suffix(".jpg")
    command = [
        "ffmpeg",
        "-y",
        "-i",
        os.fspath(file_path),
        "-q:v",
        "2",
        os.fspath(normalized_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or not normalized_path.exists():
        return file_path, f"格式未统一: {suffix} -> jpg 失败"

    file_path.unlink(missing_ok=True)
    return normalized_path, f"已统一格式: {suffix} -> .jpg"


def download_image(item: dict, output_dir: Path, timeout: int) -> dict:
    url = str(item.get("url", "")).strip()
    if not url:
        return {**item, "status": "仅链接", "error": "缺少 url"}

    base_name = sanitize_filename(str(item.get("filename") or item.get("name") or "image"))
    ext = extension_from_url(url)

    last_error = None
    for attempt in range(3):
        try:
            payload, content_type = request_url(url, timeout)
            if not ext:
                ext = EXT_BY_CONTENT_TYPE.get(content_type, ".jpg")
            file_path = output_dir / f"{base_name}{ext}"
            file_path.write_bytes(payload)
            normalized_path, normalize_note = normalize_image(file_path)
            return {
                **item,
                "status": "已下载",
                "local_file": normalized_path.name,
                "size_bytes": len(payload),
                "content_type": content_type,
                "normalize_note": normalize_note,
            }
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last_error = str(exc)
            try:
                payload, content_type = curl_fallback(url, timeout)
                if not ext:
                    ext = EXT_BY_CONTENT_TYPE.get(content_type, ".jpg") if content_type else ".jpg"
                file_path = output_dir / f"{base_name}{ext}"
                file_path.write_bytes(payload)
                normalized_path, normalize_note = normalize_image(file_path)
                return {
                    **item,
                    "status": "已下载",
                    "local_file": normalized_path.name,
                    "size_bytes": len(payload),
                    "content_type": content_type or "-",
                    "normalize_note": normalize_note,
                }
            except subprocess.CalledProcessError as curl_exc:
                last_error = f"{last_error}; curl fallback failed: {curl_exc.stderr.decode('utf-8', errors='ignore').strip()}"
            time.sleep(1 + attempt)

    return {**item, "status": "仅链接", "error": last_error or "下载失败"}

def write_report(path: Path, results: list[dict], min_local: int) -> None:
    downloaded = [item for item in results if item.get("status") == "已下载"]
    lines = [
        "# 图片候选清单",
        "",
        f"- 候选总数：{len(results)}",
        f"- 已下载：{len(downloaded)}",
        f"- 仅链接：{len(results) - len(downloaded)}",
        f"- 建议最少本地图片数：{min_local}",
        "",
        "| 序号 | 状态 | 本地文件名 | 图片链接 | 来源页面 | 备注 | 格式处理 | 失败原因 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for index, item in enumerate(results, start=1):
        lines.append(
            "| {index} | {status} | {local_file} | {url} | {source_page} | {notes} | {normalize_note} | {error} |".format(
                index=index,
                status=item.get("status", "-"),
                local_file=item.get("local_file", "-"),
                url=item.get("url", "-"),
                source_page=item.get("source_page", "-"),
                notes=str(item.get("notes", "-")).replace("\n", " "),
                normalize_note=str(item.get("normalize_note", "-")).replace("\n", " "),
                error=str(item.get("error", "-")).replace("\n", " "),
            )
        )

    if len(downloaded) < min_local:
        lines.extend(
            [
                "",
                "## 补充提醒",
                "",
                f"- 当前本地图片仅 {len(downloaded)} 张，低于建议值 {min_local} 张。",
                "- 需要继续补搜并再次执行下载，避免只剩链接候选。",
            ]
        )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    report_path = Path(args.report).expanduser().resolve()

    manifest = load_manifest(manifest_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    results = [download_image(item, output_dir, args.timeout) for item in manifest]
    write_report(report_path, results, args.min_local)

    downloaded = sum(1 for item in results if item.get("status") == "已下载")
    print(
        json.dumps(
            {
                "total": len(results),
                "downloaded": downloaded,
                "link_only": len(results) - downloaded,
                "output_dir": os.fspath(output_dir),
                "report": os.fspath(report_path),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
