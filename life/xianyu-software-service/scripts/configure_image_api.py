#!/usr/bin/env python3
"""在 xianyu-software-service/.env 中配置图像 API 凭据。"""

from __future__ import annotations

import argparse
import getpass
import json
import shlex
import subprocess
import sys
from pathlib import Path

from image_api_env import (
    credential_status,
    delete_env_credentials,
    env_path,
    write_env_credentials,
)


SCRIPT_PATH = Path(__file__).resolve()


def configure() -> int:
    api_base = getpass.getpass("API base URL（输入不回显）: ").strip().rstrip("/")
    api_key = getpass.getpass("API token（输入不回显）: ").strip()
    if not api_base.startswith("https://"):
        raise RuntimeError("API base URL 必须使用 https://")
    if not api_key:
        raise RuntimeError("API token 不能为空")
    target = write_env_credentials(api_base, api_key)
    print(f"图像 API 配置已写入: {target}")
    return 0


def open_windows_terminal() -> None:
    command = subprocess.list2cmdline([sys.executable, str(SCRIPT_PATH), "--set"])
    subprocess.Popen(
        ["cmd.exe", "/c", "start", "", "cmd.exe", "/k", command],
        close_fds=True,
    )


def open_macos_terminal() -> None:
    command = (
        f"python3 {shlex.quote(str(SCRIPT_PATH))} --set; "
        "printf '\\n配置窗口可以关闭。\\n'"
    )
    script = (
        'tell application "Terminal"\n'
        "activate\n"
        f"do script {json.dumps(command, ensure_ascii=False)}\n"
        "end tell"
    )
    subprocess.run(["osascript", "-e", script], check=True)


def open_terminal() -> int:
    if sys.platform == "darwin":
        open_macos_terminal()
    elif sys.platform == "win32":
        open_windows_terminal()
    else:
        raise RuntimeError("当前平台不支持打开配置终端")
    print("已打开本机终端，请在新窗口中完成隐藏输入。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="管理 xianyu-software-service/.env 中的图像 API 配置")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="只检查是否已配置")
    group.add_argument(
        "--set",
        "--update",
        dest="configure",
        action="store_true",
        help="新增或覆盖已保存的配置",
    )
    group.add_argument(
        "--open-terminal",
        action="store_true",
        help="打开当前系统的本机终端完成安全输入",
    )
    group.add_argument("--delete", action="store_true", help="删除已保存的配置")
    args = parser.parse_args()

    if sys.platform not in ("darwin", "win32"):
        raise RuntimeError("当前平台不支持，仅支持 macOS 和 Windows")
    if args.status:
        base_ready, key_ready = credential_status()
        print(f"API base: {'已配置' if base_ready else '未配置'}")
        print(f"API token: {'已配置' if key_ready else '未配置'}")
        return 0 if base_ready and key_ready else 1
    if args.open_terminal:
        return open_terminal()
    if args.delete:
        target = env_path()
        delete_env_credentials()
        print(f"已删除图像 API 配置: {target}")
        return 0
    return configure()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"配置失败: {exc}", file=sys.stderr)
        raise SystemExit(1)
