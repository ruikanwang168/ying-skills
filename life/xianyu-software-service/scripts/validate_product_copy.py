#!/usr/bin/env python3
"""校验商品文案是否为“标题首行 + 5 个模块”格式。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


MARKERS = [
    "【适用人群】",
    "【痛点分析】",
    "【功能介绍】",
    "【售后服务】",
    "【自我介绍】",
]
FORBIDDEN_WRAPPERS = ["【商品标题】", "【商品正文】"]


def validate(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8").strip()
    errors = []

    for wrapper in FORBIDDEN_WRAPPERS:
        if wrapper in text:
            errors.append(f"禁止包装标记: {wrapper}")

    products = [part.strip() for part in re.split(r"^---\s*$", text, flags=re.M) if part.strip()]
    if not products:
        return ["未找到商品文案"]

    for index, product in enumerate(products, start=1):
        lines = [line.strip() for line in product.splitlines() if line.strip()]
        if not lines:
            errors.append(f"第 {index} 个商品为空")
            continue

        title = lines[0]
        if title.startswith("#") or re.fullmatch(r"商品[\u4e00-\u9fa5\d]+", title):
            errors.append(f"第 {index} 个商品首行不是纯标题: {title}")
        if title.startswith("【") and title.endswith("】"):
            errors.append(f"第 {index} 个商品首行不得是模块标记: {title}")

        positions = []
        for marker in MARKERS:
            count = product.count(marker)
            if count != 1:
                errors.append(f"第 {index} 个商品 {marker} 数量为 {count}，应为 1")
            else:
                positions.append(product.index(marker))
        if len(positions) == len(MARKERS) and positions != sorted(positions):
            errors.append(f"第 {index} 个商品模块顺序错误")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="校验闲鱼商品文案格式")
    parser.add_argument("path", help="商品文案.md 路径")
    args = parser.parse_args()

    path = Path(args.path)
    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print(f"文案格式通过: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
