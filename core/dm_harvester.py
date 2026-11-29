import os
import sys
import time
import re
import sqlite3
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COOKIE_FILE = os.path.join(BASE_DIR, "cookies/thestartup_street_cookies.txt")
if not os.path.exists(COOKIE_FILE):
    COOKIE_FILE = os.path.join(BASE_DIR, "cookies.txt")

STARTUP_THREAD_URL = "https://www.instagram.com/direct/t/101996904536119/"

def parse_cookie_file(cookie_file):
    cookies = []
    if not os.path.exists(cookie_file):
        return cookies
    with open(cookie_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.strip().split('\t')
            if len(parts) >= 7:
                cookies.append({
                    'domain': parts[0],
                    'path': parts[2],
                    'secure': parts[3].lower() == 'true',
                    'expires': int(parts[4]) if parts[4].isdigit() else -1,
                    'name': parts[5],
                    'value': parts[6]
                })
    return cookies

def get_already_processed_shortcodes():
    """Fetches already processed shortcodes from history databases."""
    processed = set()
    db_candidates = [
        os.path.join(BASE_DIR, "databases", "thestartup_street_history.db"),
        os.path.join(BASE_DIR, "databases", "startup_road_history.db")
    ]
    for db_file in db_candidates:
        if os.path.exists(db_file):
            try:
                conn = sqlite3.connect(db_file)
                c = conn.cursor()
                c.execute("SELECT shortcode FROM processed_reels")
                for row in c.fetchall():
                    if row[0]:
                        processed.add(row[0].strip())
                conn.close()
            except Exception:
                pass
    return processed

def has_reached_previous_day(page):
    """Detects if scrolling has reached 'Yesterday' or earlier messages in Instagram DM."""
    from datetime import datetime, timedelta
    today_now = datetime.now()
    yesterday_str = (today_now - timedelta(days=1)).strftime("%b %d").lower()
    two_days_ago_str = (today_now - timedelta(days=2)).strftime("%b %d").lower()

    try:
        elements = page.query_selector_all("span, div, time")
        for el in elements:
            try:
                txt = el.inner_text().strip().lower()
                if not txt or len(txt) > 40:
                    continue
                if "yesterday" in txt:
                    return True, f"Encountered 'Yesterday' separator: '{txt}'"
                if yesterday_str in txt or two_days_ago_str in txt:
                    return True, f"Encountered previous date label: '{txt}'"
                if re.search(r'\b[1-9]\s*d\b', txt) or re.search(r'\b[1-9]\s*days?\s*ago\b', txt):
                    return True, f"Encountered past-day indicator: '{txt}'"
            except:
                pass
    except Exception:
        pass

    return False, ""

def get_shared_reels_from_chat(max_count=10, cookie_file=None, thread_url=None, channel_id="thestartup_street", target_user="im_raaaj_", exclude_shortcodes=None):
    alias_map = {
        "startup_road": "thestartup_street",
        "startup": "thestartup_street",
        "the_startuproad": "thestartup_street",
        "trading_pulse": "trading_road24",
        "trading_road": "trading_road24",
        "the_loan_road": "theloan_road",
        "loan_road": "theloan_road",
        "marketing_road": "marketing_road24",
        "trending_road": "viral_finds"
    }
    canonical_id = alias_map.get(channel_id, channel_id)
    is_startup = canonical_id == "thestartup_street" and target_user == "im_raaaj_"
    cfile = cookie_file or os.path.join(BASE_DIR, f"cookies/{canonical_id}_cookies.txt")
    if not os.path.exists(cfile):
        cfile = COOKIE_FILE

    target_handle = target_user.replace("@", "").strip() if target_user else "im_raaaj_"
    print(f"Navigating to Instagram chat with @{target_handle} for [{channel_id}]...")
    cookies = parse_cookie_file(cfile)
    processed_codes = get_already_processed_shortcodes()
    if exclude_shortcodes:
        processed_codes = processed_codes.union(set(exclude_shortcodes))
    print(f"Loaded {len(processed_codes)} excluded/processed shortcodes from DB & Sheet.")

    fresh_reels = []
    seen_in_session = set()

    chromium_args = [
        "--disable-dev-shm-usage",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-software-rasterizer",
        "--renderer-process-limit=2",
        "--blink-settings=imagesEnabled=false",
        "--mute-audio",
        "--disable-background-networking"
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=chromium_args)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 900}
        )
        context.add_cookies(cookies)
        page = context.new_page()

        def block_media_only(route):
            if route.request.resource_type in ["media"]:
                route.abort()
            else:
                route.continue_()
        page.route("**/*", block_media_only)

        try:
            if thread_url:
                page.goto(thread_url, timeout=35000, wait_until="domcontentloaded")
            elif is_startup:
                page.goto(STARTUP_THREAD_URL, timeout=35000, wait_until="domcontentloaded")
            else:
                page.goto(f"https://www.instagram.com/{target_handle}/", timeout=35000, wait_until="domcontentloaded")
                time.sleep(3)
                msg_btn = page.query_selector("div[role='button']:has-text('Message'), button:has-text('Message')")
                if msg_btn:
                    msg_btn.click()
                else:
                    print(f"Note: Message button not found on @{target_handle} profile for {channel_id}. Trying direct inbox search...")
                    page.goto("https://www.instagram.com/direct/inbox/", timeout=35000, wait_until="domcontentloaded")
                    time.sleep(3)
            time.sleep(3)

            not_now = page.query_selector("button:has-text('Not Now')")
            if not_now:
                not_now.click()
                time.sleep(1)

            if "/direct/t/" not in page.url:
                print(f"ℹ️ No active direct thread open for @{target_handle} (URL: {page.url}). Skipping chat scan.")
                try:
                    browser.close()
                except Exception:
                    pass
                return []

            print(f"Scanning chat from the BOTTOM (newest messages first, target={max_count} reels)...")

            max_scroll_rounds = 25
            for scroll_round in range(max_scroll_rounds):
                if len(fresh_reels) >= max_count:
                    print(f"🎯 [Target Achieved] Found all {max_count} fresh reels for today! Exiting scroll.")
                    break

                is_prev, reason = has_reached_previous_day(page)
                if is_prev:
                    print(f"\n🛑 [Previous Day Boundary Reached] {reason}.")
                    print(f"   -> We have reached yesterday's messages. Concluding scan with {len(fresh_reels)} fresh reels found.")
                    break

                cards = page.query_selector_all("div[role='button']")
                chat_cards = []
                for card in cards:
                    try:
                        box = card.bounding_box()
                        if not box or box['width'] < 100 or box['height'] < 150:
                            continue

                        card_text = card.inner_text().strip().replace('\n', ' ')

                        is_outgoing = card.evaluate("""el => {
                            let art = el.closest('div[role="article"]') || el.parentElement;
                            let p1 = art ? art.parentElement : null;
                            let p2 = p1 ? p1.parentElement : null;
                            let j1 = p1 ? window.getComputedStyle(p1).justifyContent : '';
                            let j2 = p2 ? window.getComputedStyle(p2).justifyContent : '';
                            let a1 = p1 ? window.getComputedStyle(p1).alignItems : '';
                            let a2 = p2 ? window.getComputedStyle(p2).alignItems : '';
                            return j1.includes('end') || j2.includes('end') || a1.includes('end') || a2.includes('end');
                        }""")

                        if is_outgoing or box['x'] >= 540 or box['x'] < 280:
                            continue

                        if any(skip in card_text for skip in ['Message...', 'Search', 'Send message', 'Active']):
                            continue

                        chat_cards.append((card, card_text, box['y']))
                    except Exception:
                        pass

                chat_cards.sort(key=lambda x: x[2], reverse=True)

                for card, card_text, y in chat_cards:
                    if len(fresh_reels) >= max_count:
                        break

                    creator = card_text.split()[0] if card_text else "creator"

                    try:
                        card.click(timeout=2000)
                        time.sleep(1.2)

                        cur_url = page.url
                        m = re.search(r"/(?:reel|p)/([^/?]+)", cur_url)
                        if m:
                            code = m.group(1)
                            if code not in seen_in_session:
                                seen_in_session.add(code)
                                is_already_done = code in processed_codes
                                if not is_already_done:
                                    fresh_reels.append({
                                        "shortcode": code,
                                        "url": f"https://www.instagram.com/reel/{code}/",
                                        "creator": creator
                                    })
                                    print(f"🎯 [{len(fresh_reels)}/{max_count}] Verified Fresh Startup Reel: https://www.instagram.com/reel/{code}/ (By @{creator})")
                                else:
                                    print(f"⏩ Skipping already processed startup reel: {code} (By @{creator})")

                            close_btn = page.query_selector("svg[aria-label='Close']")
                            if close_btn:
                                close_btn.click()
                                time.sleep(0.4)
                            else:
                                page.keyboard.press("Escape")
                                time.sleep(0.3)
                        else:
                            page.keyboard.press("Escape")
                            time.sleep(0.2)
                    except Exception:
                        pass

                if len(fresh_reels) >= max_count:
                    print(f"🎯 [Target Achieved] Collected {len(fresh_reels)}/{max_count} reels! Stopping.")
                    break

                page.mouse.move(600, 400)
                page.mouse.wheel(0, -1400)
                time.sleep(1.2)

                is_prev, reason = has_reached_previous_day(page)
                if is_prev:
                    print(f"\n🛑 [Previous Day Boundary Reached] {reason}.")
                    print(f"   -> Reached past yesterday's messages. Stopping scroll cleanly.")
                    break

        except Exception as e:
            print("Chat extraction error:", e)
        finally:
            browser.close()

    print(f"\nTotal Verified Fresh Startup Reels from @im_raaaj_ chat: {len(fresh_reels)}")
    return fresh_reels
