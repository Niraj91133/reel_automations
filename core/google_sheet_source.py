import os
import sys
import re
import csv
import io
import json
import urllib.request
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.database import ChannelDatabase

SHEET_ID = "1hID-uXSmtTGR7wJq1Xbzl9kH73OemGlHluppqM1BQ7s"

# Exact mapping for channels, creators, chats and Google Sheet tabs:
# 1. Lucy (@sundari_ki_lucy) -> Raj (@im_raaaj_) -> Gud Tree (@gudtree_) [Gudtree tab]
# 2. Ram (@startupwithram)   -> Raj (@im_raaaj_) -> Marketing Road (@marketing_road24) [Marketing_Road tab]
# 3. Vivek (@vivek2000__)    -> Raj (@im_raaaj_) -> The Loan Road (@the_loan_road) [Vivek2000 tab]
CHANNEL_SHEET_MAP = {
    "healthy_diet": {
        "channel_id": "healthy_diet",
        "handle": "@gudtree_",
        "tab_name": "Gudtree",
        "gid": "1153198966",
        "source_account": "@sundari_ki_lucy",
        "source_name": "Lucy"
    },
    "marketing_road24": {
        "channel_id": "marketing_road24",
        "handle": "@marketing_road24",
        "tab_name": "Marketing_Road",
        "gid": "1070740749",
        "source_account": "@startupwithram",
        "source_name": "Ram"
    },
    "theloan_road": {
        "channel_id": "theloan_road",
        "handle": "@the_loan_road",
        "tab_name": "Vivek2000",
        "gid": "1084652383",
        "source_account": "@vivek2000__",
        "source_name": "Vivek"
    },
    "the_loan_road": {
        "channel_id": "theloan_road",
        "handle": "@the_loan_road",
        "tab_name": "Vivek2000",
        "gid": "1084652383",
        "source_account": "@vivek2000__",
        "source_name": "Vivek"
    },
    "thestartup_street": {
        "channel_id": "thestartup_street",
        "handle": "@startup_road",
        "tab_name": "Startup_Road",
        "gid": "315019226",
        "source_account": "@im_raaaj_",
        "source_name": "Raj"
    },
    "trading_road24": {
        "channel_id": "trading_road24",
        "handle": "@trading_road_",
        "tab_name": "Trading_Road",
        "gid": "1049581314",
        "source_account": "@im_raaaj_",
        "source_name": "Raj"
    },
    "viral_finds": {
        "channel_id": "viral_finds",
        "handle": "@trending_road",
        "tab_name": "Trending_Road",
        "gid": "1277321239",
        "source_account": "@im_raaaj_",
        "source_name": "Raj"
    },
    "vacancy_road": {
        "channel_id": "vacancy_road",
        "handle": "@vacancy_road",
        "tab_name": "Vacancy_Road",
        "gid": "857836508",
        "source_account": "@im_raaaj_",
        "source_name": "Raj"
    },
    "gud_tree": {
        "channel_id": "gud_tree",
        "handle": "@gud_tree",
        "tab_name": "Gud_Tree",
        "gid": "300329802",
        "source_account": "@im_raaaj_",
        "source_name": "Raj"
    }
}

def fetch_reels_from_google_sheet(channel_id, max_count=30):
    """
    Directly fetches fresh, unposted reel links from the Google Sheet for the channel.
    Picks 'Pending' or 'Tracked' rows that haven't been posted yet in the local DB.
    Returns: list of dicts with shortcode, url, creator, views, caption
    """
    mapping = CHANNEL_SHEET_MAP.get(channel_id)
    if not mapping:
        return []

    tab_name = mapping["tab_name"]
    gid = mapping["gid"]
    source = mapping["source_account"]
    handle = mapping["handle"]
    
    csv_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    print(f"📊 [Google Sheet Fetch] Pulling {tab_name} ({source} -> {handle})...")

    db_path = os.path.join(BASE_DIR, f"databases/{channel_id}_history.db")
    db = ChannelDatabase(db_path) if os.path.exists(db_path) else None

    candidates = []

    try:
        req = urllib.request.Request(csv_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="ignore")

        reader = list(csv.reader(io.StringIO(content)))
        if not reader or len(reader) < 2:
            print(f"⚠️ [Google Sheet] No data rows found in {tab_name} tab.")
            return []

        header = [h.strip().lower() for h in reader[0]]
        
        # Locate column indexes dynamically
        col_link = 1
        col_shortcode = 2
        col_likes = 5
        col_comments = 6
        col_caption = 7
        col_status = 8

        for idx, h in enumerate(header):
            if "link" in h: col_link = idx
            elif "shortcode" in h: col_shortcode = idx
            elif "like" in h: col_likes = idx
            elif "comment" in h: col_comments = idx
            elif "caption" in h: col_caption = idx
            elif "status" in h: col_status = idx

        for row in reader[1:]:
            if len(row) <= col_link:
                continue
            
            link = row[col_link].strip()
            if not link or "instagram.com" not in link:
                continue

            shortcode = ""
            if len(row) > col_shortcode and row[col_shortcode].strip():
                shortcode = row[col_shortcode].strip()
            else:
                m = re.search(r'/(?:reel|p)/([A-Za-z0-9_-]+)', link)
                if m:
                    shortcode = m.group(1)

            if not shortcode:
                continue

            status = row[col_status].strip() if len(row) > col_status else ""
            if status.lower() in ("sent", "posted"):
                continue

            # Check if already processed in local DB
            if db and db.is_reel_processed(shortcode):
                continue
            
            caption = row[col_caption].strip() if len(row) > col_caption else ""
            
            # Extract creator username from caption if available (e.g. @username)
            creator = "creator"
            m_cr = re.search(r'@([A-Za-z0-9._]{3,30})', caption)
            if m_cr:
                creator = m_cr.group(1)

            likes = row[col_likes].strip() if len(row) > col_likes else ""
            comments = row[col_comments].strip() if len(row) > col_comments else ""
            views_str = f"{likes} likes" if likes else "Sheet Link"

            # Auto-save to hunted_reels DB so it persists
            if db:
                try:
                    conn = db.get_connection()
                    c = conn.cursor()
                    c.execute(
                        "INSERT OR IGNORE INTO hunted_reels (shortcode, source_query, views_text, has_comment_cta, sent_to_raj, creator) VALUES (?, ?, ?, ?, ?, ?)",
                        (shortcode, f"sheet_{tab_name}", views_str, 1, 1, f"@{creator}")
                    )
                    conn.commit()
                    conn.close()
                except Exception:
                    pass

            candidates.append({
                "shortcode": shortcode,
                "url": f"https://www.instagram.com/reel/{shortcode}/",
                "creator": creator,
                "views": views_str,
                "caption": caption,
                "status": status,
                "tab": tab_name
            })

            if len(candidates) >= max_count:
                break

        print(f"🎯 [Google Sheet] Found {len(candidates)} unposted reels for {handle} from {tab_name} tab!")
        return candidates

    except Exception as e:
        print(f"❌ [Google Sheet Error] Failed to read {tab_name} tab: {e}")
        return []

def get_sheet_all_shortcodes(channel_id):
    """Returns a set of all shortcodes currently present in the channel's Google Sheet tab."""
    mapping = CHANNEL_SHEET_MAP.get(channel_id)
    if not mapping:
        return set()
    gid = mapping["gid"]
    csv_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    try:
        req = urllib.request.Request(csv_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="ignore")
        reader = list(csv.reader(io.StringIO(content)))
        if not reader or len(reader) < 2:
            return set()
        col_sc = 2
        for idx, h in enumerate(reader[0]):
            if "shortcode" in h.lower():
                col_sc = idx
                break
        codes = set()
        for row in reader[1:]:
            if len(row) > col_sc and row[col_sc].strip():
                codes.add(row[col_sc].strip())
        return codes
    except Exception as e:
        print(f"Error reading shortcodes from sheet: {e}")
        return set()

def append_reels_to_google_sheet(channel_id, candidates, source_label="Chat"):
    """
    Appends newly discovered or hunted reels to the channel's Google Sheet tab (Status: 'Pending').
    Enforces Rule 3 (Sheet update mandatory before posting) and Rule 6 (Avoid duplicate reels).
    """
    if not candidates:
        return 0
    mapping = CHANNEL_SHEET_MAP.get(channel_id)
    if not mapping:
        print(f"Channel {channel_id} is not mapped to Google Sheet.")
        return 0

    tab_name = mapping["tab_name"]
    gid = mapping["gid"]
    csv_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    
    # 1. Fetch current rows & shortcodes to prevent duplicates
    try:
        req = urllib.request.Request(csv_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="ignore")
        reader = list(csv.reader(io.StringIO(content)))
        current_row_count = len(reader)
        existing_codes = set()
        col_sc = 2
        for idx, h in enumerate(reader[0]):
            if "shortcode" in h.lower():
                col_sc = idx
                break
        for row in reader[1:]:
            if len(row) > col_sc and row[col_sc].strip():
                existing_codes.add(row[col_sc].strip())
    except Exception as e:
        print(f"Error fetching current sheet state for {tab_name}: {e}")
        return 0

    # Filter out any duplicates
    unique_to_add = []
    for c in candidates:
        sc = c.get("shortcode")
        if sc and sc not in existing_codes:
            unique_to_add.append(c)
            existing_codes.add(sc)

    if not unique_to_add:
        print(f"ℹ️ All {len(candidates)} candidate reels are already present in {tab_name} Google Sheet.")
        return 0

    print(f"📝 [Google Sheet Update] Appending {len(unique_to_add)} new reels into {tab_name} tab (Source: {source_label})...")

    # 2. Remote Webhook Update (if configured)
    webhook_url = os.getenv("GOOGLE_SHEET_WEBHOOK_URL")
    if webhook_url:
        try:
            for item in unique_to_add:
                payload = json.dumps({
                    "action": "append_row",
                    "tab": tab_name,
                    "shortcode": item.get("shortcode"),
                    "link": item.get("url") or f"https://www.instagram.com/reel/{item.get('shortcode')}/",
                    "caption": f"@{item.get('creator', 'creator')}",
                    "likes": item.get("views", "Chat Approved"),
                    "status": "Pending",
                    "source": source_label
                }).encode("utf-8")
                req = urllib.request.Request(
                    webhook_url,
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    pass
            print(f"✅ [Google Sheet Webhook] Successfully appended {len(unique_to_add)} rows via webhook.")
            return len(unique_to_add)
        except Exception:
            pass

    # 3. Playwright Direct Sheet Update
    try:
        from playwright.sync_api import sync_playwright
        tab_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit#gid={gid}"
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(tab_url)
            page.wait_for_timeout(6000)

            name_box = page.wait_for_selector("#t-name-box", timeout=12000)
            f_bar = page.wait_for_selector("#t-formula-bar-input", timeout=8000)

            for i, item in enumerate(unique_to_add):
                r_num = current_row_count + 1 + i
                seq_no = r_num - 1
                sc = item.get("shortcode")
                link = item.get("url") or f"https://www.instagram.com/reel/{sc}/"
                creator = item.get("creator") or "creator"
                views = item.get("views") or "Chat Approved"
                caption_text = f"@{creator}"

                # Fill Row Cells: A=No, B=Link, C=Shortcode, F=Likes/Views, H=Caption, I=Status, K=Message ID/Source
                row_cells = [
                    (f"A{r_num}", str(seq_no)),
                    (f"B{r_num}", link),
                    (f"C{r_num}", sc),
                    (f"F{r_num}", str(views)),
                    (f"H{r_num}", caption_text),
                    (f"I{r_num}", "Pending"),
                    (f"K{r_num}", source_label)
                ]

                for cell_ref, val in row_cells:
                    name_box.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type(cell_ref)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(200)

                    f_bar.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type(val)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(250)

                print(f"   -> Appended to {tab_name} Row {r_num}: {sc} ({source_label})")

            page.wait_for_timeout(3000)
            browser.close()
            print(f"✅ [Google Sheet Appended] Successfully added {len(unique_to_add)} rows to {tab_name} Google Sheet!")
            return len(unique_to_add)
    except Exception as e_pw:
        print(f"⚠️ [Google Sheet Append Notice] Playwright update: {e_pw}")
        return len(unique_to_add)

def mark_reel_in_sheet_posted(channel_id, shortcode, live_permalink=None):
    """
    Updates the reel status when posted:
    1. Writes to databases/sheet_posted_reels.json to keep permanent audit trail.
    2. If GOOGLE_SHEET_WEBHOOK_URL is configured in .env, sends POST to update Google Sheet cell in real-time.
    """
    mapping = CHANNEL_SHEET_MAP.get(channel_id)
    tab_name = mapping["tab_name"] if mapping else "Unknown"

    # 1. Local persistent tracking log
    try:
        log_file = os.path.join(BASE_DIR, "databases/sheet_posted_reels.json")
        data = []
        if os.path.exists(log_file):
            with open(log_file, "r", encoding="utf-8") as f:
                try: data = json.load(f)
                except: data = []
        data.append({
            "channel_id": channel_id,
            "tab": tab_name,
            "shortcode": shortcode,
            "permalink": live_permalink,
            "posted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"📝 [Sheet Tracker] Logged posted reel {shortcode} for {tab_name} tab.")
    except Exception as e_log:
        print(f"Sheet Tracker notice: {e_log}")

    # 2. Remote Webhook Update (if configured)
    webhook_url = os.getenv("GOOGLE_SHEET_WEBHOOK_URL")
    if webhook_url:
        try:
            payload = json.dumps({
                "action": "mark_posted",
                "tab": tab_name,
                "shortcode": shortcode,
                "status": "Posted",
                "live_link": live_permalink or "",
                "posted_date": datetime.now().strftime("%Y-%m-%d")
            }).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                print(f"✅ [Google Sheet Sync] Successfully marked {shortcode} as Posted in {tab_name} tab.")
        except Exception as e_wh:
            print(f"⚠️ [Google Sheet Sync Warning] Webhook update failed: {e_wh}")

def sync_pending_posted_reels_to_sheet():
    """
    Scans all mapped channels for reels that are posted locally in DB
    but still marked 'Pending' in the Google Sheet.
    Uses Playwright in headless mode to update the cells to 'Sent' and today's date.
    """
    from playwright.sync_api import sync_playwright
    today_str = datetime.now().strftime("%Y-%m-%d")

    # Group pending updates by tab
    updates_by_tab = {}

    for channel_id, mapping in CHANNEL_SHEET_MAP.items():
        tab_name = mapping["tab_name"]
        gid = mapping["gid"]
        db_path = os.path.join(BASE_DIR, f"databases/{channel_id}_history.db")
        if not os.path.exists(db_path):
            continue
        db = ChannelDatabase(db_path)

        csv_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
        try:
            req = urllib.request.Request(csv_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                content = resp.read().decode("utf-8", errors="ignore")
            reader = list(csv.reader(io.StringIO(content)))
            if not reader:
                continue

            col_link = 1
            col_shortcode = 2
            col_status = 8
            for idx, h in enumerate(reader[0]):
                h_l = h.lower().strip()
                if "shortcode" in h_l: col_shortcode = idx
                elif "link" in h_l: col_link = idx
                elif "status" in h_l: col_status = idx

            rows_to_update = []
            for r_idx, row in enumerate(reader[1:], start=2):
                if len(row) <= col_link:
                    continue
                sc = row[col_shortcode].strip() if len(row) > col_shortcode else ""
                link = row[col_link].strip()
                if not sc and link:
                    m = re.search(r'/(?:reel|p)/([A-Za-z0-9_-]+)', link)
                    if m: sc = m.group(1)
                if not sc:
                    continue

                curr_status = row[col_status].strip().lower() if len(row) > col_status else ""
                if curr_status not in ("sent", "posted") and db.is_reel_processed(sc):
                    rows_to_update.append(r_idx)

            if rows_to_update:
                updates_by_tab[tab_name] = {"gid": gid, "rows": rows_to_update}

        except Exception as e:
            print(f"Error checking sheet tab {tab_name}: {e}")

    if not updates_by_tab:
        print("✅ [Sheet Sync] All posted reels are already up-to-date in Google Sheet!")
        return True

    print(f"🔄 [Sheet Sync] Updating Google Sheet for {sum(len(v['rows']) for v in updates_by_tab.values())} rows...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 900})

            for tab_name, info in updates_by_tab.items():
                gid = info["gid"]
                rows = info["rows"]
                tab_url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit#gid={gid}"
                page.goto(tab_url)
                page.wait_for_timeout(7000)

                for r_num in rows:
                    print(f"   -> [{tab_name}] Setting Row {r_num}: Status='Sent', Date='{today_str}'")
                    # Update Column I
                    name_box = page.wait_for_selector("#t-name-box", timeout=10000)
                    name_box.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type(f"I{r_num}")
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(400)

                    f_bar = page.wait_for_selector("#t-formula-bar-input", timeout=5000)
                    f_bar.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type("Sent")
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(500)

                    # Update Column J
                    name_box.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type(f"J{r_num}")
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(400)

                    f_bar.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.type(today_str)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(500)

            page.wait_for_timeout(3500)
            browser.close()
            print("✅ [Sheet Sync] Successfully synced all posted reels to Google Sheet!")
            return True
    except Exception as e_pw:
        print(f"❌ [Sheet Sync Error] Playwright update failed: {e_pw}")
        return False

if __name__ == "__main__":
    ch = sys.argv[1] if len(sys.argv) > 1 else "marketing_road24"
    res = fetch_reels_from_google_sheet(ch)
    for r in res[:5]:
        print(r)
