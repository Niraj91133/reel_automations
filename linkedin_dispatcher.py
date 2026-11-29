"""
linkedin_dispatcher.py
======================
Standalone 24x7 LinkedIn Auto-Dispatcher (6 Posts/Day per LinkedIn-enabled channel).
Runs completely isolated from the Instagram dispatcher on port 54331.

Daily Schedule (6 Slots IST - spaced ~2.5 hours apart for safe LinkedIn reach):
  1. 08:30 AM
  2. 11:00 AM
  3. 01:30 PM
  4. 04:00 PM
  5. 06:30 PM
  6. 09:00 PM
"""

import os
import sys
import glob
import json
import time
import socket
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

BASE_DIR = str(Path(__file__).resolve().parent)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config_manager import get_channel_config
from core.database import ChannelDatabase
from core.telegram_hub import TelegramHub
from core.linkedin_publisher import (
    LinkedInPublisher,
    LinkedInCircuitError,
    generate_linkedin_post_text,
)

LINKEDIN_DISPATCHER_PORT = 54331
EMERGENCY_LOCK_PATH = os.path.join(BASE_DIR, "databases", "EMERGENCY_HALT_POSTING.lock")

LINKEDIN_SLOTS_IST = [
    (1, 8, 30),
    (2, 11, 0),
    (3, 13, 30),
    (4, 16, 0),
    (5, 18, 30),
    (6, 21, 0),
]

MIN_GAP_SECONDS = 7200  # 2 hours minimum gap between posts on the same LinkedIn profile


def _acquire_singleton_lock():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", LINKEDIN_DISPATCHER_PORT))
        sock.listen(1)
        return sock
    except socket.error:
        print(f"🛑 Another linkedin_dispatcher.py instance is already running on port {LINKEDIN_DISPATCHER_PORT}. Exiting.")
        sys.exit(0)


def _ensure_linkedin_table(db: ChannelDatabase):
    conn = db.get_connection()
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS linkedin_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    shortcode TEXT UNIQUE,
                    creator TEXT,
                    title TEXT,
                    post_id TEXT,
                    post_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
    finally:
        conn.close()


def _get_today_linkedin_stats(db: ChannelDatabase):
    _ensure_linkedin_table(db)
    today = datetime.now().strftime("%Y-%m-%d")
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM linkedin_posts WHERE created_at LIKE ?", (f"{today}%",))
        today_count = cur.fetchone()[0]

        cur.execute("SELECT shortcode FROM linkedin_posts")
        posted_codes = {r[0] for r in cur.fetchall() if r[0]}

        cur.execute("SELECT creator FROM linkedin_posts WHERE created_at LIKE ?", (f"{today}%",))
        today_creators = {(r[0] or "").strip().lower() for r in cur.fetchall() if r[0]}

        cur.execute("SELECT created_at FROM linkedin_posts ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        last_epoch = 0.0
        if row and row[0]:
            try:
                last_epoch = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S").timestamp()
            except Exception:
                last_epoch = 0.0
        return today_count, posted_codes, today_creators, last_epoch
    finally:
        conn.close()


def _mark_linkedin_posted(db: ChannelDatabase, shortcode: str, creator: str, title: str, post_id: str, post_url: str):
    _ensure_linkedin_table(db)
    now_ist = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = db.get_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO linkedin_posts (shortcode, creator, title, post_id, post_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (shortcode, creator, title, post_id, post_url, now_ist),
            )
    finally:
        conn.close()


def _find_candidate_for_linkedin(workspace_dir: str, posted_codes: set, today_creators: set):
    """
    Searches archive/ first (so Instagram's active queue isn't touched), then tomorrow_reels/.
    Respects creator diversity (1 creator per day on LinkedIn).
    """
    search_dirs = [
        os.path.join(workspace_dir, "tomorrow_reels", "archive"),
        os.path.join(workspace_dir, "tomorrow_reels"),
    ]
    fallback = None
    for d in search_dirs:
        if not os.path.exists(d):
            continue
        vids = sorted(glob.glob(os.path.join(d, "ready_*.mp4")), reverse=True)
        for vf in vids:
            if vf.endswith(".tg_comp.mp4") or "claiming_" in os.path.basename(vf):
                continue
            mf = vf.rsplit(".", 1)[0] + ".json"
            if not os.path.exists(mf):
                continue
            try:
                with open(mf, "r", encoding="utf-8") as jf:
                    meta = json.load(jf)
            except Exception:
                continue
            sc = meta.get("shortcode")
            if not sc or sc in posted_codes:
                continue
            cr = (meta.get("creator") or "").strip().lower()
            if cr and cr not in ("creator", "unknown", "") and cr in today_creators:
                if not fallback:
                    fallback = (vf, meta)
                continue
            return vf, meta
    return fallback if fallback else (None, None)


def _discover_linkedin_channels():
    """Finds all enabled channels in configs/ that have LinkedIn credentials configured."""
    channels = []
    cfg_dir = os.path.join(BASE_DIR, "configs")
    for path in sorted(glob.glob(os.path.join(cfg_dir, "*.json"))):
        ch_id = os.path.splitext(os.path.basename(path))[0]
        try:
            cfg = get_channel_config(ch_id)
            if not cfg.get("enabled", True):
                continue
            creds = cfg.get("credentials", {})
            li_token = creds.get("linkedin_access_token", "").strip()
            li_urn = creds.get("linkedin_person_urn", "").strip()
            if li_token and li_urn and not li_token.startswith("${"):
                channels.append((ch_id, cfg))
        except Exception:
            continue
    return channels


def _get_jittered_slots_for_today(now: datetime):
    """Adds deterministic per-day human jitter (-8 to +16 mins) to each slot so timestamps look 100% organic."""
    import hashlib
    date_str = now.strftime("%Y-%m-%d")
    elapsed = []
    for s, h, m in LINKEDIN_SLOTS_IST:
        seed = int(hashlib.md5(f"{date_str}-{s}".encode()).hexdigest()[:8], 16)
        jitter_min = (seed % 25) - 8  # -8 to +16 minutes
        total_min = (h * 60) + m + jitter_min
        jh, jm = divmod(total_min, 60)
        if (now.hour > jh) or (now.hour == jh and now.minute >= jm):
            elapsed.append(s)
    return elapsed


def run_linkedin_dispatcher():
    _lock = _acquire_singleton_lock()
    print("=" * 72)
    print("  💼 LINKEDIN 6-POST/DAY AUTO-DISPATCHER ACTIVE (BRUTAL GUARD ON)")
    print("=" * 72)
    print("Schedule (IST): ~08:30 AM | ~11:00 AM | ~01:30 PM | ~04:00 PM | ~06:30 PM | ~09:00 PM (±human jitter)")
    print(f"Singleton Port: {LINKEDIN_DISPATCHER_PORT} (Locked)\n")

    circuit_lockout_until = {}

    while True:
        if os.path.exists(EMERGENCY_LOCK_PATH):
            print("🛑 Emergency halt lock active. Sleeping 60s...")
            time.sleep(60)
            continue

        now = datetime.now()
        elapsed_slots = _get_jittered_slots_for_today(now)
        target_by_now = len(elapsed_slots)

        if target_by_now > 0:
            channels = _discover_linkedin_channels()
            for ch_id, cfg in channels:
                if time.time() < circuit_lockout_until.get(ch_id, 0):
                    continue

                display_name = cfg.get("display_name", ch_id)
                creds = cfg["credentials"]
                db = ChannelDatabase(cfg["runtime"]["db_path"])
                today_count, posted_codes, today_creators, last_epoch = _get_today_linkedin_stats(db)

                if today_count >= 6 or today_count >= target_by_now:
                    continue

                elapsed_since_last = time.time() - last_epoch
                if last_epoch > 0 and elapsed_since_last < MIN_GAP_SECONDS:
                    continue

                vf, meta = _find_candidate_for_linkedin(
                    cfg["runtime"]["workspace_dir"], posted_codes, today_creators
                )
                if not vf or not meta:
                    print(f"⚠️ [LinkedIn | {display_name}] No unposted video found in cache/archive.")
                    continue

                sc = meta.get("shortcode", "")
                creator = meta.get("creator", "creator")
                title = meta.get("title", "Industry Insight")
                ig_cap = meta.get("caption", "")

                print(f"\n💼 [LinkedIn Trigger] {display_name}: Slot #{today_count + 1}/6 ({title.replace(chr(10), ' ')})...")
                try:
                    pub = LinkedInPublisher(creds["linkedin_access_token"], creds["linkedin_person_urn"])
                    li_text = generate_linkedin_post_text(
                        display_name=display_name,
                        niche_desc=cfg.get("description", ""),
                        title=title,
                        ig_caption=ig_cap,
                        creator=creator,
                        gemini_api_key=creds.get("gemini_api_key", ""),
                    )
                    res = pub.publish_video(video_path=vf, commentary=li_text, title=title.replace("\n", " "))
                    _mark_linkedin_posted(db, sc, creator, title, res.get("post_id", ""), res.get("post_url", ""))
                    print(f"🎉 [LinkedIn LIVE] {display_name} Slot #{today_count + 1}/6: {res.get('post_url')}")

                    try:
                        hub = TelegramHub(creds.get("telegram_bot_token"), creds.get("telegram_chat_id"))
                        hub.send_message(
                            f"💼 <b>LinkedIn {display_name} Post #{today_count + 1}/6 LIVE!</b>\n\n"
                            f"🎬 <b>Title:</b> {title.replace(chr(10), ' ')}\n"
                            f"🔗 <b>Watch Post:</b> {res.get('post_url')}"
                        )
                    except Exception:
                        pass
                except LinkedInCircuitError as e_circ:
                    wait_hrs = 24 if e_circ.status_code in (401, 403) else 4
                    circuit_lockout_until[ch_id] = time.time() + (wait_hrs * 3600)
                    print(f"🛑 [LINKEDIN CIRCUIT BREAKER] {display_name} locked for {wait_hrs}h: {e_circ}")
                    try:
                        hub = TelegramHub(creds.get("telegram_bot_token"), creds.get("telegram_chat_id"))
                        hub.send_message(
                            f"🚨 <b>LinkedIn Circuit Breaker Triggered ({display_name})</b>\n"
                            f"HTTP {e_circ.status_code} detected. Auto-paused for {wait_hrs} hours to protect account."
                        )
                    except Exception:
                        pass
                except Exception as e_li:
                    print(f"❌ [LinkedIn Error | {display_name}]: {e_li}")

        time.sleep(60)


if __name__ == "__main__":
    run_linkedin_dispatcher()
