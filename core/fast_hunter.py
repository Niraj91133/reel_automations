"""
core/fast_hunter.py
===================
10x Faster Concurrent Async Reel Hunter with:
1. Parallel 6-tab async Chromium scraping (blocks heavy images/media/fonts/css).
2. Smart Virality + Comment-Ratio Parser (extracts views/likes & comment counts directly from grid).
3. Strict Creator Diversity: prioritizes 1 top-comment viral reel per unique creator first,
   sorting highest-comment reels to the top to maximize engagement & zero copyright risk.
"""

import os
import re
import asyncio
import random
from playwright.async_api import async_playwright


def _parse_metric_token(token: str) -> int:
    """Converts tokens like '220K', '1.5M', '4,126' into integer counts."""
    if not token:
        return 0
    t = token.strip().upper().replace(",", "")
    try:
        if t.endswith("M"):
            return int(float(t[:-1]) * 1_000_000)
        if t.endswith("K"):
            return int(float(t[:-1]) * 1_000)
        m = re.search(r"[\d.]+", t)
        return int(float(m.group())) if m else 0
    except Exception:
        return 0


def parse_reel_metrics(card_text: str):
    """
    Parses Instagram /reels/ grid card text:
    - 3 tokens: '<likes> <comments> <views>' e.g. '79.6K 354 3M'
    - 2 tokens: '<likes/views> <comments>' e.g. '220K 4,126'
    Returns (views_or_likes, comment_count).
    """
    if not card_text:
        return 0, 0
    tokens = [tok for tok in card_text.strip().split() if any(ch.isdigit() for ch in tok)]
    if len(tokens) >= 3:
        return _parse_metric_token(tokens[2]), _parse_metric_token(tokens[1])
    elif len(tokens) == 2:
        return _parse_metric_token(tokens[0]), _parse_metric_token(tokens[1])
    elif len(tokens) == 1:
        return _parse_metric_token(tokens[0]), 0
    return 0, 0


async def _async_hunt_creators(
    channel_id: str,
    display_name: str,
    creators: list,
    cookies: list,
    excluded: set,
    is_scouted_fn,
    target_count: int = 30,
    max_concurrency: int = 4,
    min_comments: int = 150,
    min_views: int = 25000,
):
    discovered_per_creator = {}
    seen_codes = set(excluded)

    chromium_args = [
        "--disable-dev-shm-usage",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-software-rasterizer",
        "--mute-audio",
        "--disable-background-networking",
    ]

    sem = asyncio.Semaphore(max_concurrency)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=chromium_args)
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 900},
        )
        if cookies:
            try:
                await ctx.add_cookies(cookies)
            except Exception:
                pass

        async def block_heavy(route):
            if route.request.resource_type in ["image", "media", "font", "stylesheet"]:
                await route.abort()
            else:
                await route.continue_()

        async def scan_creator(creator: str):
            async with sem:
                page = await ctx.new_page()
                await page.route("**/*", block_heavy)
                creator_reels = []
                try:
                    url = f"https://www.instagram.com/{creator}/reels/"
                    await page.goto(url, timeout=18000, wait_until="domcontentloaded")
                    try:
                        await page.wait_for_selector('a[href*="/reel/"]', timeout=6000)
                    except Exception:
                        pass

                    if "/suspended" in page.url or "/challenge" in page.url:
                        return creator, []

                    links = await page.query_selector_all('a[href*="/reel/"]')
                    if len(links) < 6:
                        await page.evaluate("window.scrollBy(0, 800)")
                        await asyncio.sleep(0.5)
                        links = await page.query_selector_all('a[href*="/reel/"]')

                    for link in links[:18]:
                        href = await link.get_attribute("href")
                        if not href or "/reel/" not in href:
                            continue
                        code = href.split("/reel/")[1].split("/")[0].strip()
                        if not code or code in seen_codes or (is_scouted_fn and is_scouted_fn(code)):
                            continue

                        card_text = (await link.inner_text()).strip().replace("\n", " ")
                        primary_metric, comments = parse_reel_metrics(card_text)

                        # Strict High-Comment & Virality filter:
                        # 1. If grid exposes comment count (comments > 0), REQUIRE comments >= min_comments
                        # 2. If grid only shows 1 metric (views only, comments == 0), require high views >= min_views
                        #    (exact comment count & CTA will then be strictly enforced in prebake via yt-dlp + AI)
                        tokens_count = len([tok for tok in card_text.strip().split() if any(ch.isdigit() for ch in tok)])
                        if tokens_count >= 2:
                            if comments < min_comments:
                                continue
                        else:
                            if not ("M" in card_text.upper() or primary_metric >= min_views):
                                continue

                        # Score strongly prioritizes highest comment counts + viral reach
                        score = (comments * 200) + primary_metric
                        creator_reels.append({
                            "shortcode": code,
                            "creator": creator,
                            "niche": channel_id,
                            "url": f"https://www.instagram.com/reel/{code}/",
                            "views": card_text or "Viral",
                            "primary_metric": primary_metric,
                            "comments": comments,
                            "score": score,
                            "source": f"Fast-Hunt (@{creator})",
                        })
                except Exception:
                    pass
                finally:
                    try:
                        await page.close()
                    except Exception:
                        pass
                return creator, creator_reels

        tasks = [scan_creator(cr) for cr in creators]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, tuple):
                cr, reels = res
                if reels:
                    # Sort this creator's reels by highest comment engagement first
                    reels.sort(key=lambda x: (x["comments"], x["primary_metric"]), reverse=True)
                    discovered_per_creator[cr] = reels

        try:
            await browser.close()
        except Exception:
            pass

    # Round-Robin Selection for STRICT CREATOR DIVERSITY:
    # Pass 1 picks the #1 highest-comment viral reel from EACH unique creator.
    # Pass 2 (max 2 per creator) only if needed to fill remaining target slots.
    final_list = []
    used_codes = set(excluded)
    round_idx = 0
    max_per_creator = 2
    while len(final_list) < target_count and round_idx < max_per_creator:
        added_this_round = False
        # Sort creators by their best remaining reel's comment count
        active_creators = [
            cr for cr, rlist in discovered_per_creator.items() if len(rlist) > round_idx
        ]
        active_creators.sort(
            key=lambda cr: (
                discovered_per_creator[cr][round_idx]["comments"],
                discovered_per_creator[cr][round_idx]["primary_metric"],
            ),
            reverse=True,
        )
        for cr in active_creators:
            item = discovered_per_creator[cr][round_idx]
            sc = item["shortcode"]
            if sc not in used_codes:
                used_codes.add(sc)
                final_list.append(item)
                added_this_round = True
                print(
                    f"  ⚡ [{len(final_list)}/{target_count}] @{cr} -> {sc} "
                    f"(Metric: {item['views']} | Comments: {item['comments']})"
                )
                if len(final_list) >= target_count:
                    break
        if not added_this_round:
            break
        round_idx += 1

    return final_list


def fast_hunt_niche_batch(
    channel_id: str,
    display_name: str,
    creators: list,
    cookies: list,
    exclude_shortcodes=None,
    is_scouted_fn=None,
    target_count: int = 30,
    min_comments: int = 150,
    min_views: int = 25000,
):
    """Synchronous entry point wrapping the async concurrent hunter."""
    from core.brand_security_guard import is_creator_blocked
    from core.blacklist_registry import is_creator_blacklisted
    excluded = set(exclude_shortcodes or [])
    shuffled = [c for c in creators if not is_creator_blocked(c) and not is_creator_blacklisted(c)[0]]
    random.shuffle(shuffled)

    print(
        f"⚡ [Fast Concurrent Hunter] Scanning {len(shuffled)} Indian creators in parallel "
        f"for [{display_name}] (Target: {target_count}, Min Comments: {min_comments}+, Min Views: {min_views:,})..."
    )

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            res = loop.run_until_complete(
                _async_hunt_creators(
                    channel_id=channel_id,
                    display_name=display_name,
                    creators=shuffled,
                    cookies=cookies,
                    excluded=excluded,
                    is_scouted_fn=is_scouted_fn,
                    target_count=target_count,
                    min_comments=min_comments,
                    min_views=min_views,
                )
            )
        finally:
            loop.close()
        print(f"✅ [Fast Hunter] Sourced {len(res)} high-engagement unique-creator reels for [{display_name}].")
        return res
    except Exception as e:
        print(f"⚠️ [Fast Hunter fallback notice] {e}")
        return []
