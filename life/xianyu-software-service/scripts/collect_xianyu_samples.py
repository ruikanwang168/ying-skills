#!/usr/bin/env python3
"""使用 Skill 内置的 xianyu_spider 采集能力保存闲鱼公开搜索样本。"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

try:
    from playwright.async_api import async_playwright
except ModuleNotFoundError:
    async_playwright = None


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_USER_DATA_DIR = SKILL_DIR / ".runtime" / "playwright-data"
DEFAULT_BROWSER_CHANNEL = os.environ.get(
    "XIANYU_BROWSER_CHANNEL", os.environ.get("BROWSER_CHANNEL", "chrome")
)
DEFAULT_HEADLESS = os.environ.get(
    "XIANYU_BROWSER_HEADLESS", os.environ.get("BROWSER_HEADLESS", "false")
).lower() == "true"
DEFAULT_LOGIN_WAIT_SECONDS = int(
    os.environ.get(
        "XIANYU_LOGIN_WAIT_SECONDS",
        os.environ.get("MANUAL_LOGIN_WAIT_SECONDS", "120"),
    )
)
DEFAULT_PAGE_TIMEOUT_SECONDS = 30


def normalize_image_url(image_url: str) -> str:
    """补全协议相对图片地址。"""
    if image_url.startswith("//"):
        return f"https:{image_url}"
    return image_url


def normalize_publish_time(text: str) -> str:
    """把页面上的相对发布时间转换为统一字符串。"""
    text = (text or "").strip()
    now = datetime.now()

    if not text:
        return "未知时间"
    if "刚刚" in text:
        return now.strftime("%Y-%m-%d %H:%M")

    patterns = [
        (r"(\d+)\s*分钟前", "minutes"),
        (r"(\d+)\s*小时前", "hours"),
        (r"(\d+)\s*天前", "days"),
    ]
    for pattern, unit in patterns:
        match = re.search(pattern, text)
        if match:
            return (now - timedelta(**{unit: int(match.group(1))})).strftime(
                "%Y-%m-%d %H:%M"
            )

    return "未知时间"


async def dismiss_blocking_overlays(page) -> None:
    """关闭广告或引导遮罩，不主动操作登录凭据。"""
    for selector in ("div[class*='closeIconBg']", "[class*='closeIcon']"):
        try:
            close_button = page.locator(selector).first
            if await close_button.count() > 0:
                await close_button.click(timeout=1000)
                await page.wait_for_timeout(300)
        except Exception:
            pass

    try:
        await page.evaluate(
            """
            () => {
                const selectors = [
                    '[class*="closeIconBg"]',
                    '[class*="download-bar"]',
                    '[class*="guide"]'
                ];
                for (const selector of selectors) {
                    for (const node of document.querySelectorAll(selector)) {
                        node.style.display = 'none';
                        node.remove?.();
                    }
                }
                document.body.style.overflow = 'auto';
            }
            """
        )
    except Exception:
        pass


async def wait_for_search_ready(page, headless: bool, login_wait_seconds: int) -> None:
    """等待首页搜索框；需要登录时只等待用户手动完成。"""
    await dismiss_blocking_overlays(page)
    search_input = page.locator('input[class*="search-input"]').first
    try:
        await search_input.wait_for(state="visible", timeout=8000)
        return
    except Exception as exc:
        if headless:
            raise RuntimeError("无头模式下未检测到搜索框，请先用可视模式完成登录") from exc

    print(
        f"请在打开的浏览器中手动完成登录，程序将最多等待 {login_wait_seconds} 秒..."
    )
    deadline = asyncio.get_running_loop().time() + login_wait_seconds
    while asyncio.get_running_loop().time() < deadline:
        try:
            await dismiss_blocking_overlays(page)
            if await search_input.is_visible():
                return
        except Exception:
            pass
        await asyncio.sleep(1)
    raise RuntimeError("等待登录超时，请完成登录后重试")


async def wait_for_manual_login_if_needed(
    page, headless: bool, login_wait_seconds: int
) -> None:
    """搜索页出现登录弹窗时等待用户手动处理。"""
    login_modal = page.locator(
        "[class*='login-modal-wrap'], [class*='login-modal']"
    ).first
    try:
        if await login_modal.count() == 0 or not await login_modal.is_visible():
            return
    except Exception:
        return

    if headless:
        raise RuntimeError("搜索需要登录，请关闭无头模式并在浏览器中手动登录")

    print(
        f"检测到登录弹窗，请手动完成登录，程序将最多等待 {login_wait_seconds} 秒..."
    )
    deadline = asyncio.get_running_loop().time() + login_wait_seconds
    while asyncio.get_running_loop().time() < deadline:
        try:
            if await login_modal.count() == 0 or not await login_modal.is_visible():
                await page.wait_for_timeout(1000)
                return
        except Exception:
            return
        await asyncio.sleep(1)
    raise RuntimeError("检测到登录弹窗且等待超时，请完成登录后重试")


async def wait_for_search_results(page, timeout_seconds: int) -> None:
    """等待搜索页至少渲染一条商品卡片。"""
    timeout_ms = timeout_seconds * 1000
    await page.wait_for_url("**/search**", timeout=timeout_ms)
    await page.wait_for_selector("a[href*='/item?id=']", timeout=timeout_ms)
    await page.wait_for_timeout(1000)


async def apply_latest_sort(page) -> None:
    """尽量切换到最新排序，失败时保留当前排序。"""
    try:
        await page.locator("div[class*='search-select-title-container']").filter(
            has_text="新发布"
        ).first.click(timeout=8000)
        latest_option = page.locator("div[class*='search-select-item']").filter(
            has_text="最新"
        ).first
        await latest_option.wait_for(state="visible", timeout=5000)
        await latest_option.click(timeout=5000)
        await page.wait_for_timeout(1500)
    except Exception as exc:
        print(f"最新排序设置失败，继续使用当前排序: {exc}", file=sys.stderr)


async def extract_products_from_page(page) -> list[dict]:
    """从搜索结果页 DOM 提取公开商品字段。"""
    items = await page.evaluate(
        r"""
        () => {
            const compact = (value) => (value || '').replace(/[ \t]+/g, ' ').trim();
            const preserveLines = (value) => (value || '')
                .replace(/\r/g, '')
                .split('\n')
                .map((line) => line.replace(/[ \t]+/g, ' ').trimEnd())
                .join('\n')
                .trim();
            const cards = [...document.querySelectorAll('a[href*="/item?id="]')];

            return cards.map((card) => {
                const titleNode = card.querySelector('[class*="row1-wrap-title"]');
                const priceNumberNode = card.querySelector('[class*="price-wrap"] [class*="number"]');
                const priceDescNode = card.querySelector('[class*="price-desc"]');
                const serviceTexts = [...card.querySelectorAll('[class*="gradient-image-text"], [class*="row2-wrap-service"]')]
                    .map((node) => compact(node.textContent))
                    .filter(Boolean);
                const sellerText = compact(card.querySelector('[class*="seller-text"]')?.textContent);
                const creditText = compact(card.querySelector('[class*="credit-container"]')?.textContent);
                const image = card.querySelector('img[class*="feeds-image"]');

                return {
                    title: preserveLines(titleNode?.innerText || titleNode?.textContent || titleNode?.getAttribute('title') || ''),
                    price: priceNumberNode ? `¥${compact(priceNumberNode.textContent)}` : compact(priceDescNode?.textContent),
                    area: sellerText || '地区未知',
                    seller: creditText || '未知卖家',
                    link: card.href,
                    image_url: image?.src || '',
                    publish_text: serviceTexts.find((text) => /刚刚|分钟前|小时前|天前|发布|降价/.test(text)) || '未知时间',
                };
            });
        }
        """
    )

    products = []
    for item in items:
        link = item.get("link", "")
        if not link:
            continue
        products.append(
            {
                "商品标题": item.get("title") or "未知标题",
                "当前售价": item.get("price") or "价格异常",
                "发货地区": item.get("area") or "地区未知",
                "卖家昵称": item.get("seller") or "未知卖家",
                "商品链接": link,
                "商品图片链接": normalize_image_url(item.get("image_url", "")),
                "发布时间": normalize_publish_time(item.get("publish_text", "")),
            }
        )
    return products


async def goto_next_page(page, current_page: int, timeout_seconds: int) -> bool:
    """切换到下一页；没有可用分页按钮时返回 False。"""
    buttons = page.locator("button[class*='search-pagination-arrow-container']")
    if await buttons.count() < 2:
        return False

    next_button = buttons.nth(1)
    try:
        if await next_button.is_disabled():
            return False
    except Exception:
        return False

    current_active = page.locator(
        "div[class*='search-pagination-page-box-active']"
    ).first
    current_text = (await current_active.text_content() or "").strip()
    await next_button.click(timeout=8000)

    try:
        await page.wait_for_function(
            """
            (previous) => {
                const active = document.querySelector('div[class*="search-pagination-page-box-active"]');
                return active && active.textContent.trim() !== previous;
            }
            """,
            arg=current_text,
            timeout=timeout_seconds * 1000,
        )
    except Exception:
        await page.wait_for_timeout(1500)

    await page.wait_for_selector(
        "a[href*='/item?id=']", timeout=timeout_seconds * 1000
    )
    print(f"已切换到第 {current_page + 1} 页")
    return True


async def scrape_keyword(
    page,
    keyword: str,
    max_pages: int,
    headless: bool,
    login_wait_seconds: int,
    timeout_seconds: int,
) -> list[dict]:
    """在已有浏览器会话中采集一个关键词。"""
    search_url = f"https://www.goofish.com/search?q={quote(keyword)}"
    await page.goto(
        search_url,
        wait_until="domcontentloaded",
        timeout=timeout_seconds * 1000,
    )
    await page.wait_for_timeout(1000)
    await wait_for_manual_login_if_needed(page, headless, login_wait_seconds)
    try:
        await wait_for_search_results(page, timeout_seconds)
    except Exception:
        await wait_for_manual_login_if_needed(page, headless, login_wait_seconds)
        await wait_for_search_results(page, timeout_seconds)
    await dismiss_blocking_overlays(page)
    await apply_latest_sort(page)

    products = []
    seen_links = set()
    current_page = 1
    while current_page <= max_pages:
        print(f"正在采集“{keyword}”第 {current_page} 页")
        for item in await extract_products_from_page(page):
            unique_link = item["商品链接"].split("&", 1)[0]
            if unique_link in seen_links:
                continue
            seen_links.add(unique_link)
            products.append(item)

        if current_page >= max_pages:
            break
        if not await goto_next_page(page, current_page, timeout_seconds):
            break
        current_page += 1
    return products


def should_fallback_to_bundled_browser(exc: Exception) -> bool:
    """仅在系统浏览器通道不存在时回退到 Playwright Chromium。"""
    message = str(exc).lower()
    return "executable doesn't exist" in message or "is not found" in message


async def launch_context(playwright, args: argparse.Namespace):
    """启动持久化浏览器上下文并复用本 Skill 的登录状态。"""
    user_data_dir = Path(args.user_data_dir).expanduser().resolve()
    user_data_dir.mkdir(parents=True, exist_ok=True)
    launch_options = {
        "user_data_dir": str(user_data_dir),
        "headless": args.headless,
        "viewport": {"width": 1440, "height": 900},
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        ),
    }
    channel = args.browser_channel.strip()
    if channel.lower() not in ("", "chromium", "bundled", "none"):
        launch_options["channel"] = channel

    try:
        return await playwright.chromium.launch_persistent_context(**launch_options)
    except Exception as exc:
        if "channel" not in launch_options or not should_fallback_to_bundled_browser(exc):
            raise RuntimeError(f"无法启动浏览器: {exc}") from exc
        missing_channel = launch_options.pop("channel")
        print(
            f"未找到浏览器通道 {missing_channel}，改用 Playwright Chromium。",
            file=sys.stderr,
        )
        try:
            return await playwright.chromium.launch_persistent_context(**launch_options)
        except Exception as fallback_exc:
            raise RuntimeError(
                "无法启动 Playwright Chromium，请运行 `python -m playwright install chromium`"
            ) from fallback_exc


async def collect(args: argparse.Namespace) -> dict:
    """执行多关键词采集并返回兼容的原始样本结构。"""
    if async_playwright is None:
        raise RuntimeError(
            "缺少 Playwright，请运行 `python -m pip install -r xianyu-software-service/requirements.txt`"
        )

    captured_at = datetime.now().astimezone().isoformat(timespec="seconds")
    searches = []
    async with async_playwright() as playwright:
        context = await launch_context(playwright, args)
        page = context.pages[0] if context.pages else await context.new_page()
        try:
            await page.goto(
                "https://www.goofish.com",
                wait_until="domcontentloaded",
                timeout=args.page_timeout * 1000,
            )
            await wait_for_search_ready(
                page, headless=args.headless, login_wait_seconds=args.login_wait
            )

            for keyword in args.keywords:
                items = await scrape_keyword(
                    page,
                    keyword=keyword,
                    max_pages=args.max_pages,
                    headless=args.headless,
                    login_wait_seconds=args.login_wait,
                    timeout_seconds=args.page_timeout,
                )
                searches.append(
                    {
                        "status": "success",
                        "keyword": keyword,
                        "category": args.category,
                        "total_results": len(items),
                        "new_records": 0,
                        "new_record_ids": [],
                        "items": items,
                    }
                )
        finally:
            await context.close()

    return {
        "source": "xianyu_spider",
        "collector_mode": "embedded",
        "captured_at": captured_at,
        "keywords": args.keywords,
        "max_pages_per_keyword": args.max_pages,
        "searches": searches,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="使用 Skill 内置的 xianyu_spider 能力采集闲鱼公开搜索样本"
    )
    parser.add_argument("keywords", nargs="+", help="搜索关键词，可传多个")
    parser.add_argument("--max-pages", type=int, default=1, help="每个关键词页数")
    parser.add_argument("--category", default="软件服务调研")
    parser.add_argument("--output", required=True, help="输出 JSON 路径")
    parser.add_argument(
        "--user-data-dir",
        default=os.environ.get("XIANYU_BROWSER_DATA_DIR", str(DEFAULT_USER_DATA_DIR)),
        help="持久化浏览器登录状态目录",
    )
    parser.add_argument(
        "--browser-channel",
        default=DEFAULT_BROWSER_CHANNEL,
        help="浏览器通道；使用 chromium 可强制选择 Playwright Chromium",
    )
    headless_group = parser.add_mutually_exclusive_group()
    headless_group.add_argument(
        "--headless", dest="headless", action="store_true", help="使用无头浏览器"
    )
    headless_group.add_argument(
        "--headed", dest="headless", action="store_false", help="使用可视浏览器"
    )
    parser.set_defaults(headless=DEFAULT_HEADLESS)
    parser.add_argument(
        "--login-wait",
        type=int,
        default=DEFAULT_LOGIN_WAIT_SECONDS,
        help="等待用户手动登录的秒数",
    )
    parser.add_argument(
        "--page-timeout",
        type=int,
        default=DEFAULT_PAGE_TIMEOUT_SECONDS,
        help="页面加载和结果等待的秒数",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.max_pages < 1 or args.max_pages > 5:
        parser.error("--max-pages 必须在 1 到 5 之间")
    if args.login_wait <= 0 or args.page_timeout <= 0:
        parser.error("--login-wait 和 --page-timeout 必须大于 0")

    payload = asyncio.run(collect(args))
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total = sum(len(item.get("items", [])) for item in payload["searches"])
    print(f"已保存 {total} 条本次搜索样本: {output.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("采集已取消", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"采集失败: {exc}", file=sys.stderr)
        raise SystemExit(1)
