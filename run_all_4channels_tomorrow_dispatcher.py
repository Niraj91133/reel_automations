import os
import sys
import time
import glob
import json
import random
import socket
import atexit
import re
import subprocess
import requests
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config_manager import get_channel_config
from core.publisher import InstagramPublisher
from core.telegram_hub import TelegramHub
from core.database import ChannelDatabase, is_reel_processed_globally

DISPATCHER_LOCK_PORT = 54325
_dispatcher_socket = None

EMERGENCY_LOCK_PATH = os.path.join(BASE_DIR, "databases", "EMERGENCY_HALT_POSTING.lock")

def check_emergency_halt():
    if os.path.exists(EMERGENCY_LOCK_PATH):
        print("\n🛑🛑🛑 [EMERGENCY HALT ACTIVE] 🛑🛑🛑")
        print("Posting has been GLOBALLY DISABLED by user instruction ('sara posting rok do').")
        print("To re-enable, remove databases/EMERGENCY_HALT_POSTING.lock\n")
        sys.exit(0)

_REFILL_PROCESSES = {}
_REFILL_LAST_RUN = {}
_REFILL_COOLDOWN_SECS = 5400  # 90 minutes cooldown per channel
_MAX_CONCURRENT_REFILLS = 2

def _trigger_background_refill(channel_id, display_name):
    """Non-blocking background auto-hunt + render when a channel's buffer is empty."""
    now = time.time()
    # Prune finished processes
    for ch, proc in list(_REFILL_PROCESSES.items()):
        if proc.poll() is not None:
            _REFILL_PROCESSES.pop(ch, None)

    if channel_id in _REFILL_PROCESSES:
        return
    if now - _REFILL_LAST_RUN.get(channel_id, 0) < _REFILL_COOLDOWN_SECS:
        return
    if len(_REFILL_PROCESSES) >= _MAX_CONCURRENT_REFILLS:
        return

    try:
        cfg = get_channel_config(channel_id)
        daily_limit = min(cfg.get("content_settings", {}).get("daily_post_limit", 9), 9)
        hunt_count = 12
        render_count = 6
        cmd = [
            sys.executable, "-c",
            (
                f"from night_hunt_pipeline import run_night_hunt; "
                f"from night_render_pipeline import run_night_render; "
                f"run_night_hunt('{channel_id}', {hunt_count}); "
                f"run_night_render('{channel_id}', {render_count})"
            ),
        ]
        log_dir = os.path.join(BASE_DIR, "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_file = open(os.path.join(log_dir, f"auto_refill_{channel_id}.log"), "a", encoding="utf-8")
        proc = subprocess.Popen(cmd, cwd=BASE_DIR, stdout=log_file, stderr=subprocess.STDOUT)
        _REFILL_PROCESSES[channel_id] = proc
        _REFILL_LAST_RUN[channel_id] = now
        print(f"🏹 [Auto-Refill Triggered] {display_name} buffer empty -> hunting {hunt_count} & rendering {render_count} reels in background (PID {proc.pid}).")
    except Exception as e:
        print(f"⚠️ [Auto-Refill Notice] Could not start background refill for {display_name}: {e}")

check_emergency_halt()

def acquire_dispatcher_lock():
    """Guarantees only ONE single instance of this dispatcher can run on the entire machine."""
    check_emergency_halt()
    global _dispatcher_socket
    try:
        _dispatcher_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _dispatcher_socket.bind(('127.0.0.1', DISPATCHER_LOCK_PORT))
        _dispatcher_socket.listen(1)

        lock_dir = os.path.join(BASE_DIR, "databases", "locks")
        os.makedirs(lock_dir, exist_ok=True)
        pid_file = os.path.join(lock_dir, "dispatcher.pid")
        with open(pid_file, "w") as f:
            f.write(str(os.getpid()))

        def cleanup():
            try:
                if os.path.exists(pid_file):
                    os.remove(pid_file)
            except Exception:
                pass
        atexit.register(cleanup)
        return True
    except OSError:
        print("🛑 [Dispatcher Singleton Lock] Another instance of the dispatcher is ALREADY running!")
        print("   Exiting immediately to prevent duplicate posting.")
        sys.exit(0)

CHANNELS = [
    ("thestartup_street", "🚀 Startup Road", "@startup_road"),
    ("healthy_diet", "🥗 Gud Tree", "@gudtree_"),
    ("trading_road24", "📊 Trading Knowledge", "@trading_road24"),
    ("theloan_road", "💳 The Loan Road", "@the_loan_road"),
    ("marketing_road24", "📱 Marketing Road", "@marketing_road24"),
    ("viral_finds", "🛍️ Trending Road", "@trending_road"),
    ("vacancy_road", "💼 Vacancy Road", "@vacancy_road"),
    ("gud_tree", "🥗 GudTree", "@gud_tree")
]

# 9 Slots across 06:00 AM - 09:50 PM (~118.75 minutes apart, strictly inside 6 AM - 10 PM)
def generate_9_slots(total_slots=9):
    slots = []
    start_total = 6 * 60       # 06:00 AM
    end_total = 21 * 60 + 50   # 09:50 PM (strictly before 10:00 PM)
    interval = (end_total - start_total) / (total_slots - 1)
    for i in range(total_slots):
        m_total = int(start_total + i * interval)
        h = m_total // 60
        m = m_total % 60
        slots.append((i + 1, h, m))
    return slots

SCHEDULE_SLOTS = generate_9_slots(9)

def get_video_duration(video_path):
    """Probes video duration in seconds. Returns float or None."""
    try:
        import subprocess
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path],
            capture_output=True, text=True, timeout=8
        )
        if res.returncode == 0 and res.stdout.strip():
            return float(res.stdout.strip())
    except Exception:
        pass
    return None

def recover_stale_claiming_files(queue_dir):
    """Auto-heals any claiming_* files left by dead/crashed processes."""
    import psutil
    for f in glob.glob(os.path.join(queue_dir, "claiming_*")):
        bname = os.path.basename(f)
        parts = bname.split("_")
        if len(parts) >= 4 and parts[0] == "claiming":
            try:
                pid = int(parts[2])
                if (not psutil.pid_exists(pid)) or (time.time() - os.path.getmtime(f) > 600):
                    target_name = "_".join(parts[3:])
                    target_path = os.path.join(queue_dir, target_name)
                    if not os.path.exists(target_path):
                        os.rename(f, target_path)
                        print(f"🔄 [Auto-Heal] Recovered stale lock: {bname} -> {target_name}")
                    else:
                        os.remove(f)
            except Exception:
                pass

def find_safe_backup_reel(channel_id, queue_dir, db):
    """
    Auto-Backfill Safety Net:
    Scans the queue directory for ANY unposted, 100% compliant reel.
    Guarantees you NEVER lose daily post quotas due to rejections!
    """
    from core.compliance_guard import is_reel_compliant

    all_vids = sorted(glob.glob(os.path.join(queue_dir, "ready_*.mp4")))
    for vf in all_vids:
        if vf.endswith(".tg_comp.mp4") or "claiming_" in os.path.basename(vf):
            continue
        # Meta Reels strictly requires duration between 3.0s and 89.0s
        dur = get_video_duration(vf)
        if dur is not None and (dur < 3.0 or dur > 89.0):
            continue
        mf = vf.rsplit(".", 1)[0] + ".json"
        if not os.path.exists(mf):
            continue
        try:
            with open(mf, 'r', encoding='utf-8') as f:
                meta = json.load(f)
            shortcode = meta.get("shortcode")
            if not shortcode or db.is_reel_processed(shortcode) or is_reel_processed_globally(shortcode, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                continue
            is_safe, _ = is_reel_compliant(meta.get("title", ""), meta.get("hook_pill", ""), meta.get("caption", ""))
            if is_safe:
                print(f"🔄 [Auto-Backfill Safety Net] Using backup reel: '{meta.get('title')}' ({dur:.1f}s)")
                return vf, meta
        except:
            continue
    return None, None

def is_caption_hook_duplicate(publisher, caption, threshold=6):
    """
    Checks the last `threshold` posts published on Instagram to ensure
    the candidate caption hook (first line) is not identical to a recent post.
    Protects the account against spam shadowbans!
    """
    if not publisher or not publisher.is_configured():
        return False, ""
    
    cand_hook = (caption or "").strip().split("\n")[0].strip()
    if len(cand_hook) < 10:
        return False, ""
    
    cand_clean = re.sub(r'[^a-zA-Z0-9]', '', cand_hook.lower())[:35]
    if not cand_clean:
        return False, ""

    try:
        from core.publisher import BASE_URL
        url = f"{BASE_URL}/{publisher.account_id}/media?fields=id,caption,permalink&limit={threshold}&access_token={publisher.token}"
        r = requests.get(url, timeout=8)
        items = r.json().get("data", [])
        for item in items:
            live_cap = (item.get("caption") or "").strip().split("\n")[0].strip()
            live_clean = re.sub(r'[^a-zA-Z0-9]', '', live_cap.lower())[:35]
            if cand_clean == live_clean:
                return True, item.get("permalink", "")
    except Exception:
        pass
    return False, ""

def publish_channel_slot(channel_id, display_name, handle, slot_num, queue_dir):
    check_emergency_halt()
    config = get_channel_config(channel_id)
    if not config.get("enabled", True):
        return False

    from core.iron_shield import CircuitBreaker
    is_locked, lock_reason = CircuitBreaker.is_channel_locked(channel_id)
    if is_locked:
        print(f"🛑 [Circuit Breaker Lock] {display_name} is locked: {lock_reason}. Skipping slot #{slot_num}.")
        return False

    creds = config.get("credentials", {})
    hub = TelegramHub(creds.get("telegram_bot_token"), creds.get("telegram_chat_id"))
    publisher = InstagramPublisher(creds.get("instagram_account_id"), creds.get("page_access_token"))
    db = ChannelDatabase(config["runtime"]["db_path"])

    recover_stale_claiming_files(queue_dir)

    vid_pattern = os.path.join(queue_dir, f"ready_{slot_num:02d}_*.mp4")
    meta_pattern = os.path.join(queue_dir, f"ready_{slot_num:02d}_*.json")

    vid_files = [f for f in glob.glob(vid_pattern) if "claiming_" not in os.path.basename(f) and not f.endswith(".tg_comp.mp4")]
    meta_files = [f for f in glob.glob(meta_pattern) if "claiming_" not in os.path.basename(f)]

    candidate_vid = None
    candidate_meta = None

    if vid_files and meta_files:
        try:
            with open(meta_files[0], 'r', encoding='utf-8') as f:
                m = json.load(f)
            shortcode = m.get("shortcode")
            if shortcode and not db.is_reel_processed(shortcode) and not is_reel_processed_globally(shortcode, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                dur = get_video_duration(vid_files[0])
                if dur is not None and (dur < 3.0 or dur > 89.0):
                    print(f"🛑 [Duration Guard BLOCKED] Slot #{slot_num} ({os.path.basename(vid_files[0])}) rejected: {dur:.1f}s violates Meta 90s limit. Finding safe backup...")
                else:
                    from core.compliance_guard import is_reel_compliant
                    is_safe, reason = is_reel_compliant(m.get("title", ""), m.get("hook_pill", ""), m.get("caption", ""))
                    if is_safe:
                        candidate_vid = vid_files[0]
                        candidate_meta = m
                    else:
                        print(f"🛑 [Compliance Guard BLOCKED] Slot #{slot_num} rejected: {reason}. Finding safe backup...")
        except Exception as e:
            pass

    # If slot video is missing or was rejected -> AUTO-BACKFILL from queue!
    if not candidate_vid:
        candidate_vid, candidate_meta = find_safe_backup_reel(channel_id, queue_dir, db)

    # NON-BLOCKING GUARANTEE: If queue is completely empty, do NOT block other channels with heavy browser hunting!
    # Trigger background auto-hunt + render (max 2 concurrent, 90m cooldown per channel) and skip slot cleanly.
    if not candidate_vid or not candidate_meta:
        print(f"⏭️ [{display_name}] Buffer empty. Skipping slot #{slot_num} cleanly so other channels can post immediately.")
        _trigger_background_refill(channel_id, display_name)
        try:
            from core.sentinel import alert_queue_depleted
            alert_queue_depleted(channel_id, display_name, slot_num)
        except Exception:
            pass
        return False

    shortcode = candidate_meta.get("shortcode")
    # STRICT IDEMPOTENCY CHECK: Ensure reel has NOT already been processed in DB (globally)
    if shortcode and (db.is_reel_processed(shortcode) or is_reel_processed_globally(shortcode, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None)):
        print(f"⚠️ [{display_name}] Reel {shortcode} was ALREADY processed in DB (globally)! Moving to archive.")
        try:
            from core.sentinel import alert_duplicate_blocked
            alert_duplicate_blocked(channel_id, display_name, shortcode, candidate_meta.get("title", ""))
        except Exception:
            pass
        try:
            import shutil
            arch_dir = os.path.join(queue_dir, "archive")
            os.makedirs(arch_dir, exist_ok=True)
            if os.path.exists(candidate_vid):
                shutil.move(candidate_vid, os.path.join(arch_dir, os.path.basename(candidate_vid)))
            meta_f = candidate_vid.rsplit(".", 1)[0] + ".json"
            if os.path.exists(meta_f):
                shutil.move(meta_f, os.path.join(arch_dir, os.path.basename(meta_f)))
        except:
            pass
        return False

    # ATOMIC CLAIMING: Rename ready files to claiming_* before any network activity
    claimed_vid = None
    claimed_meta_path = None
    orig_vid_path = candidate_vid
    orig_meta_path = candidate_vid.rsplit(".", 1)[0] + ".json"
    try:
        vid_dir = os.path.dirname(orig_vid_path)
        vid_name = os.path.basename(orig_vid_path)
        claimed_vid = os.path.join(vid_dir, f"claiming_{slot_num:02d}_{os.getpid()}_{vid_name}")
        os.rename(orig_vid_path, claimed_vid)

        if os.path.exists(orig_meta_path):
            meta_name = os.path.basename(orig_meta_path)
            claimed_meta_path = os.path.join(vid_dir, f"claiming_{slot_num:02d}_{os.getpid()}_{meta_name}")
            os.rename(orig_meta_path, claimed_meta_path)
    except Exception as e_claim:
        print(f"⚠️ [{display_name}] Could not claim video (race condition avoided: {e_claim}). Skipping slot.")
        return False

    vid_file = claimed_vid
    meta = candidate_meta
    title = meta.get("title", f"Post #{slot_num}")
    caption = meta.get("caption", f"Insights from {handle}")
    creator = meta.get("creator", "creator")

    # ANTI-SHADOWBAN GUARD: Check if caption hook matches any recent live post on Instagram
    is_dup, dup_url = is_caption_hook_duplicate(publisher, caption)
    if is_dup:
        print(f"⚠️ [{display_name}] Duplicate caption hook detected (matches live post {dup_url})! Re-generating unique caption...")
        try:
            from core.caption_engine import generate_rich_caption
            new_cap = generate_rich_caption(channel_id, title=title, hook_pill=meta.get("hook_pill", ""), creator=creator)
            is_dup_again, _ = is_caption_hook_duplicate(publisher, new_cap)
            if not is_dup_again:
                caption = new_cap
                print(f"✅ [{display_name}] Successfully generated unique fresh hook!")
            else:
                # Append unique edition marker so Meta's deduplicator accepts it
                caption = f"{new_cap}\n\n💡 Edition #{slot_num} • {datetime.now().strftime('%d %b %Y')}"
        except Exception as e_regen:
            print(f"Caption regen fallback: {e_regen}")
            caption = f"{caption}\n\n💡 Daily Insight #{slot_num}"

    print(f"\n🚀 [{display_name}] Publishing Slot #{slot_num}/9: {title}...")

    try:
        sent, cdn_url = hub.send_video_with_cdn_url(vid_file, f"<b>[{display_name}]</b>\n\n{caption}")
        if sent and cdn_url and publisher.is_configured():
            first_comment = config.get("content_settings", {}).get("first_comment_template")
            pub_res = publisher.publish_reel(
                public_video_url=cdn_url,
                caption=caption,
                creator_username=creator,
                first_comment=first_comment
            )
            if pub_res and "permalink" in pub_res:
                link = pub_res["permalink"]
                print(f"🎉 SUCCESS! [{display_name}] Slot #{slot_num} LIVE: {link}")
                hub.send_message(
                    f"🎉 <b>{display_name} Reel #{slot_num}/9 LIVE!</b>\n\n"
                    f"🎬 <b>Title:</b> {title}\n"
                    f"🔗 <b>Watch Reel:</b> {link}"
                )
                db.mark_reel_processed(shortcode, creator, title, link)
                try:
                    from core.google_sheet_source import mark_reel_in_sheet_posted
                    mark_reel_in_sheet_posted(channel_id, shortcode, link)
                except Exception as e_sheet_mark:
                    print(f"Sheet sync notice for {channel_id}: {e_sheet_mark}")
                # Auto-archive published reel to keep queue pristine and avoid ghost re-use
                try:
                    import shutil
                    arch_dir = os.path.join(queue_dir, "archive")
                    os.makedirs(arch_dir, exist_ok=True)
                    clean_vid_name = os.path.basename(orig_vid_path)
                    clean_meta_name = os.path.basename(orig_meta_path)
                    if os.path.exists(vid_file):
                        shutil.move(vid_file, os.path.join(arch_dir, clean_vid_name))
                    if claimed_meta_path and os.path.exists(claimed_meta_path):
                        shutil.move(claimed_meta_path, os.path.join(arch_dir, clean_meta_name))
                    tg_comp = vid_file.rsplit(".", 1)[0] + ".tg_comp.mp4"
                    if os.path.exists(tg_comp):
                        try: os.remove(tg_comp)
                        except: pass
                    print(f"📦 [Archive] Moved posted reel {shortcode} to archive folder.")
                except Exception as e_arch:
                    print(f"Archiving notice: {e_arch}")
                return True
            else:
                err_msg = pub_res.get("error", "Unknown error") if pub_res else "No response"
                print(f"⚠️ [{display_name}] Meta API response note: {err_msg}")
                try:
                    from core.sentinel import alert_posting_failure, alert_token_error
                    err_str = str(err_msg).lower()
                    if any(k in err_str for k in ["permission", "oauthexception", "token", "unsupported", "does not exist"]):
                        alert_token_error(channel_id, display_name, err_msg)
                    else:
                        alert_posting_failure(channel_id, display_name, slot_num, err_msg, title)
                except Exception:
                    pass
        else:
            print(f"⚠️ [{display_name}] Telegram upload or publisher not configured properly.")
            try:
                from core.sentinel import alert_posting_failure
                alert_posting_failure(channel_id, display_name, slot_num, "Telegram CDN upload failed or publisher unconfigured", title)
            except Exception:
                pass
    except Exception as e:
        print(f"❌ Error publishing slot #{slot_num} for {channel_id}: {e}")
        try:
            from core.sentinel import alert_crash
            alert_crash("publish_channel_slot", e, f"Channel: {display_name}, Slot: #{slot_num}")
        except Exception:
            pass

    # If publishing did not succeed, unclaim so it can be retried cleanly
    try:
        if claimed_vid and os.path.exists(claimed_vid):
            os.rename(claimed_vid, orig_vid_path)
        if claimed_meta_path and os.path.exists(claimed_meta_path):
            os.rename(claimed_meta_path, orig_meta_path)
    except Exception as e_unclaim:
        print(f"Notice during unclaiming: {e_unclaim}")
    return False

def get_channel_last_post_epoch(db_path):
    """Retrieves the timestamp of the last posted reel from DB to enforce half-hour gap even across restarts."""
    try:
        import sqlite3
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT created_at FROM processed_reels WHERE permalink LIKE 'http%' ORDER BY id DESC LIMIT 1")
        row = c.fetchone()
        conn.close()
        if row and row[0]:
            try:
                dt = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")
                diff_seconds = (datetime.now() - dt).total_seconds()
                # If negative (e.g. clock jitter), treat as just posted
                diff_seconds = max(0, diff_seconds)
                return time.time() - diff_seconds
            except:
                pass
    except Exception:
        pass
    return 0

def run_all_channels_dispatcher(run_once=False):
    acquire_dispatcher_lock()

    print("========================================================")
    print("  🚀 7-CHANNEL 9 REELS/DAY REVIVAL DISPATCHER")
    print("========================================================")
    print("Channels:")
    for ch, name, handle in CHANNELS:
        print(f"  • {name} ({handle}) ➔ 9 Reels / Day (Hard Cap)")
    print(f"\nTotal Target: {len(CHANNELS) * 9} Reels / Day")
    print("Time Window: 06:00 AM - 10:00 PM (Every ~1h 55m)")
    print("Architecture: Database-Backed Persistent Scheduler")
    print("Anti-Spam Pacing: Strict 110 min (~1h 50m) gap per channel")
    print("========================================================\n")

    MIN_GAP_PER_CHANNEL = 6600      # 110 minutes minimum gap on the SAME channel (9 posts across 16h)
    CROSS_CHANNEL_STAGGER = 120     # 2 minutes stagger between different channels
    last_post_time = {}
    global_last_post_time = 0

    for ch_id, name, handle in CHANNELS:
        cfg = get_channel_config(ch_id)
        if cfg.get("enabled", True):
            epoch = get_channel_last_post_epoch(cfg["runtime"]["db_path"])
            last_post_time[ch_id] = epoch
            if epoch > global_last_post_time:
                global_last_post_time = epoch

    print(f"⏱️ Cross-Channel Stagger Active: 2 minutes between different IDs.")
    print(f"⏱️ Per-Channel Pacing Active: 110 minutes (~1h 50m) between posts on the same ID.\n")

    while True:
        now = datetime.now()

        # ☀️ STRICT DAYTIME POSTING WINDOW: 06:00 AM – 10:00 PM IST
        # Between 10:00 PM and 06:00 AM IST, posting is strictly PAUSED.
        is_night_window = (now.hour < 6) or (now.hour >= 22)
        if not run_once and is_night_window:
            time.sleep(60)
            continue

        # Calculate target slots that should be published by current wall-clock time
        elapsed_slots = [
            s for s, h, m in SCHEDULE_SLOTS 
            if (now.hour > h) or (now.hour == h and now.minute >= m)
        ]
        target_slots_by_now = len(elapsed_slots)
        if target_slots_by_now == 0 and not run_once:
            time.sleep(30)
            continue

        # Dynamic Fair-Share Scheduler:
        # Collect candidate channels and sort by highest deficit & longest time without post.
        # This completely eliminates starvation and guarantees all channels stay in sync.
        candidate_pool = []
        for ch_id, name, handle in CHANNELS:
            cfg = get_channel_config(ch_id)
            if not cfg.get("enabled", True):
                continue
            pause_until_str = cfg.get("instagram_paused_until", "").strip()
            if pause_until_str:
                try:
                    if now < datetime.strptime(pause_until_str, "%Y-%m-%d %H:%M:%S"):
                        continue
                except Exception:
                    pass
            db = ChannelDatabase(cfg["runtime"]["db_path"])
            posted_today = db.get_today_count()
            last_time = last_post_time.get(ch_id, 0)
            elapsed_channel = time.time() - last_time
            deficit = target_slots_by_now - posted_today

            candidate_pool.append({
                "ch_id": ch_id,
                "name": name,
                "handle": handle,
                "cfg": cfg,
                "db": db,
                "posted_today": posted_today,
                "last_time": last_time,
                "elapsed_channel": elapsed_channel,
                "deficit": deficit
            })

        # Sort: Primary = highest deficit, Secondary = longest time since last post
        candidate_pool.sort(key=lambda x: (x["deficit"], x["elapsed_channel"]), reverse=True)

        any_action = False
        elapsed_since_global = time.time() - global_last_post_time

        for cand in candidate_pool:
            ch_id = cand["ch_id"]
            name = cand["name"]
            handle = cand["handle"]
            cfg = cand["cfg"]
            posted_today_count = cand["posted_today"]
            elapsed_since_channel = cand["elapsed_channel"]

            daily_limit = min(cfg.get("content_settings", {}).get("daily_post_limit", 9), 9)
            channel_min_gap = 12600 if daily_limit <= 4 else MIN_GAP_PER_CHANNEL

            # If this channel is behind the scheduled target and hasn't hit its daily_limit:
            if posted_today_count < target_slots_by_now and posted_today_count < daily_limit:
                if cand['deficit'] >= 3 and cand['elapsed_channel'] > 2700:
                    try:
                        from core.sentinel import alert_schedule_lag
                        alert_schedule_lag(ch_id, name, posted_today_count, target_slots_by_now, cand['elapsed_channel'] / 60)
                    except Exception:
                        pass

                # Enforce:
                # 1. Cross-channel stagger
                # 2. Per-channel pacing (20m for 30/day channels, 2h for 6/day warm-up channels)
                if (elapsed_since_global >= CROSS_CHANNEL_STAGGER or run_once) and \
                   (elapsed_since_channel >= channel_min_gap or run_once):
                    next_slot = posted_today_count + 1
                    queue_dir = os.path.join(cfg["runtime"]["workspace_dir"], "tomorrow_reels")
                    print(f"\n⏰ [Fair Schedule Trigger] {name}: Posted {posted_today_count}/{daily_limit} (Deficit: {cand['deficit']}, Last posted: {elapsed_since_channel/60:.1f}m ago). Dispatching Slot #{next_slot}...")
                    
                    try:
                        success = publish_channel_slot(ch_id, name, handle, next_slot, queue_dir)
                    except Exception as e_dispatch:
                        print(f"❌ Error during dispatch: {e_dispatch}")
                        try:
                            from core.sentinel import alert_crash
                            alert_crash("publish_channel_slot", e_dispatch, f"Channel: {name}, Slot: #{next_slot}")
                        except Exception:
                            pass
                        success = False
                    if success:
                        now_epoch = time.time()
                        last_post_time[ch_id] = now_epoch
                        global_last_post_time = now_epoch
                        any_action = True
                        try:
                            from core.google_sheet_source import sync_pending_posted_reels_to_sheet
                            sync_pending_posted_reels_to_sheet()
                        except Exception as e_sync:
                            print(f"Sheet auto-sync note: {e_sync}")
                        break  # Yield to wait the 5-minute stagger window before next channel
                    else:
                        # On temporary failure, back off 3 minutes before retrying this channel
                        last_post_time[ch_id] = time.time() - (MIN_GAP_PER_CHANNEL - 180)

        if run_once:
            print("Run-once cycle completed.")
            break

        # Heartbeat check every 30 seconds
        time.sleep(30)

if __name__ == '__main__':
    run_once_mode = "--catchup" in sys.argv or "--run-once" in sys.argv
    run_all_channels_dispatcher(run_once=run_once_mode)
