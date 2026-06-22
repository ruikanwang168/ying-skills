#!/usr/bin/env python3
"""
合成主图 — 把文案叠加到大模型底图上，产出最终主图 PNG

用法：
    python3 合成主图.py -f 主图提示词.txt -i 底图.png -o 主图-合成.png
    python3 合成主图.py -f 主图提示词.txt -i 底图.png   # 默认输出 主图-合成.png

提示词文件格式（与 大模型主图.py 相同）：
    TITLE: Python开发
    LOCALITY: 全程远程 · 快速交付
    TARGET: 爬虫 · 自动化 · 小程序
    TRUST: 5年经验 · 响应快
    CTA: 点我想要 · 免费咨询

布局（800x800）：
    上方 y=0~220     半透明深色遮罩 + TITLE 大字
    中部 y=280~420   LOCALITY（行1）+ TARGET（行2）
    中下 y=460~540   CTA 圆角按钮
    底部 y=620~680   TRUST 小字
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("错误：请先安装 Pillow：pip install pillow", file=sys.stderr)
    sys.exit(1)

# 字段解析
FIELD_PATTERNS = {
    "TITLE":    re.compile(r"^TITLE\s*:\s*(.+)$",    re.MULTILINE),
    "LOCALITY": re.compile(r"^LOCALITY\s*:\s*(.+)$", re.MULTILINE),
    "TARGET":   re.compile(r"^TARGET\s*:\s*(.+)$",   re.MULTILINE),
    "TRUST":    re.compile(r"^TRUST\s*:\s*(.+)$",    re.MULTILINE),
    "CTA":      re.compile(r"^CTA\s*:\s*(.+)$",      re.MULTILINE),
}

# 中文字体候选（macOS）
FONT_CANDIDATES = [
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def find_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def parse_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for k, pat in FIELD_PATTERNS.items():
        m = pat.search(text or "")
        if m:
            fields[k] = (m.group(1) or "").strip()
    return fields


def draw_rounded_rect(draw: ImageDraw.ImageDraw, xy: tuple, radius: int, fill: tuple) -> None:
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill)


def center_text(draw: ImageDraw.ImageDraw, text: str, y: int, font: ImageFont.FreeTypeFont,
                fill: tuple, width: int = 800, stroke_width: int = 0,
                stroke_fill: tuple | None = None) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (width - tw) // 2
    draw.text((x, y), text, font=font, fill=fill,
              stroke_width=stroke_width, stroke_fill=stroke_fill)


def composite(bg_path: Path, fields: dict[str, str], output_path: Path) -> None:
    img = Image.open(bg_path).convert("RGBA").resize((800, 800), Image.LANCZOS)
    overlay = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    W = 800

    # ── 顶部遮罩（半透明深色条，让标题文字清晰）──
    top_mask = Image.new("RGBA", (800, 200), (0, 0, 0, 130))
    overlay.paste(top_mask, (0, 0))

    # ── TITLE 大字 ──
    font_title = find_font(90)
    center_text(draw, fields.get("TITLE", ""), y=50, font=font_title,
                fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 200))

    # ── LOCALITY / TARGET 信息条 ──
    # 半透明白底信息卡片
    draw_rounded_rect(draw, (50, 270, 750, 430), radius=20, fill=(255, 255, 255, 210))
    font_info = find_font(40)
    font_info2 = find_font(36)
    draw_info = ImageDraw.Draw(overlay)
    center_text(draw_info, fields.get("LOCALITY", ""), y=292, font=font_info,
                fill=(30, 60, 120, 255))
    center_text(draw_info, fields.get("TARGET", ""), y=358, font=font_info2,
                fill=(60, 90, 160, 255))

    # ── CTA 圆角按钮 ──
    btn_color = (220, 50, 50, 230)
    draw_rounded_rect(draw, (160, 460, 640, 548), radius=42, fill=btn_color)
    font_btn = find_font(40)
    center_text(draw, fields.get("CTA", ""), y=478, font=font_btn,
                fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(160, 20, 20, 200))

    # ── TRUST 底部信任背书 ──
    # 底部半透明遮罩
    bottom_mask = Image.new("RGBA", (800, 110), (0, 0, 0, 130))
    overlay.paste(bottom_mask, (0, 690))
    font_small = find_font(32)
    center_text(draw, fields.get("TRUST", ""), y=710, font=font_small,
                fill=(230, 230, 230, 255))

    # 合并
    result = Image.alpha_composite(img, overlay).convert("RGB")
    result.save(output_path, "PNG", optimize=True)
    print(f"已保存: {output_path.resolve()}", file=sys.stderr)


def main() -> int:
    p = argparse.ArgumentParser(description="把文案叠加到大模型底图上，生成最终主图")
    p.add_argument("-f", "--file", type=Path, required=True,
                   help="提示词文件（含 TITLE/LOCALITY/TARGET/TRUST/CTA 字段）")
    p.add_argument("-i", "--input", type=Path, required=True,
                   help="大模型生成的底图 PNG")
    p.add_argument("-o", "--output", type=Path, default=Path("主图-合成.png"),
                   help="输出路径（默认 主图-合成.png）")
    args = p.parse_args()

    if not args.file.is_file():
        print(f"错误：提示词文件不存在 {args.file}", file=sys.stderr)
        return 1
    if not args.input.is_file():
        print(f"错误：底图文件不存在 {args.input}", file=sys.stderr)
        return 1

    text = args.file.read_text(encoding="utf-8")
    fields = parse_fields(text)
    missing = [k for k in ["TITLE", "LOCALITY", "TARGET", "TRUST", "CTA"]
               if k not in fields or not fields[k].strip()]
    if missing:
        print(f"错误：缺少字段 {', '.join(missing)}，请检查提示词文件格式", file=sys.stderr)
        return 1

    composite(args.input, fields, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
