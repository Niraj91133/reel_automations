"""
core/ai_sentinel.py
===================
Autonomous SRE & Predictive Sentinel AI Bot for 6-Channel Instagram Pipeline.

Capabilities:
1. Deep Telemetry Gathering (Meta Graph API, Gemini Keys, Buffers, SQLite Databases, Disk, Process Watchdog).
2. Gemini AI Deep Reasoning & Predictive Failure Analysis (Forecasting buffer runouts, API rate limits, pacing bottlenecks).
3. Instant Telegram Dispatch (Detailed Executive Health Audit delivered directly to user's Telegram).
4. Persistent Audit History (Tracks system reliability trends over time).
"""

import os
import sys
import time
import json
import glob
import sqlite3
import shutil
import socket
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

# Ensure root directory is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from google import genai
from core.config_manager import get_channel_config
from core.telegram_hub import TelegramHub

DEFAULT_TELEGRAM_BOT_TOKEN = "8149202459:AAGRZBE4uZY7UXUV4HySazIuc-M5V2hHK8A"
DEFAULT_TELEGRAM_CHAT_ID = "711598335"

ACTIVE_CHANNELS = [
    ("thestartup_street", "🚀 Startup Road", "@startup_road"),
    ("healthy_diet", "🥗 Gud Tree", "@gudtree_"),
    ("theloan_road", "💳 The Loan Road", "@the_loan_road"),
    ("trading_road24", "📊 Trading Road 24", "@trading_road24"),
    ("marketing_road24", "📱 Marketing Road 24", "@marketing_road24"),
    ("viral_finds", "🛍️ Trending Road", "@trending_road")
]

class SentinelBot:
    def __init__(self, bot_token=None, chat_id=None):
        self.bot_token = bot_token or DEFAULT_TELEGRAM_BOT_TOKEN
        self.chat_id = chat_id or DEFAULT_TELEGRAM_CHAT_ID
        self.hub = TelegramHub(self.bot_token, self.chat_id)
        self.audit_log_file = BASE_DIR / "databases" / "sentinel_audit_history.jsonl"
        self.audit_log_file.parent.mkdir(parents=True, exist_ok=True)
        self.last_blocker_alerts = {}  # Tracks timestamp of sent alerts to prevent alert fatigue

    def _get_ist_time(self):
        """Returns current Indian Standard Time as formatted string."""
        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        return ist_now.strftime("%Y-%m-%d %I:%M:%S %p IST")

    # ==========================================
    # 1. LIVE TELEMETRY COLLECTION
    # ==========================================
    def collect_telemetry(self):
        """Gathers granular real-time telemetry from every tier of the pipeline."""
        print("🔍 [Sentinel AI] Gathering full pipeline telemetry...")
        telemetry = {
            "timestamp_ist": self._get_ist_time(),
            "channels": {},
            "system": {},
            "dispatcher_active": False,
            "recent_log_anomalies": []
        }

        # Check running processes & dispatcher status
        telemetry["dispatcher_active"] = False
        try:
            # 1. Socket check on port 54325
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            res = s.connect_ex(('127.0.0.1', 54325))
            s.close()
            if res == 0:
                telemetry["dispatcher_active"] = True
        except:
            pass

        # 2. Fallback pid file check
        if not telemetry["dispatcher_active"]:
            pid_file = BASE_DIR / "databases" / "locks" / "dispatcher.pid"
            if pid_file.exists():
                try:
                    with open(pid_file, "r") as pf:
                        dpid = int(pf.read().strip())
                    import psutil
                    if psutil.pid_exists(dpid):
                        telemetry["dispatcher_active"] = True
                        telemetry["dispatcher_pid"] = dpid
                except:
                    pass

        # 3. Fallback psutil process iteration
        if not telemetry["dispatcher_active"]:
            try:
                import psutil
                for p in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        cmd = p.info.get('cmdline') or []
                        cmd_str = " ".join(cmd)
                        if "run_all_4channels_tomorrow_dispatcher.py" in cmd_str:
                            telemetry["dispatcher_active"] = True
                            telemetry["dispatcher_pid"] = p.info.get('pid')
                            break
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        continue
            except Exception:
                pass

        # Check Disk & Cache Space
        try:
            total, used, free = shutil.disk_usage("C:/")
            telemetry["system"]["disk_free_gb"] = round(free / (1024**3), 2)
            telemetry["system"]["disk_total_gb"] = round(total / (1024**3), 2)
            
            cache_dir = Path("C:/reel_cache")
            if cache_dir.exists():
                cache_size = sum(f.stat().st_size for f in cache_dir.glob('**/*') if f.is_file())
                telemetry["system"]["reel_cache_mb"] = round(cache_size / (1024**2), 2)
            else:
                telemetry["system"]["reel_cache_mb"] = 0
        except Exception as e:
            telemetry["system"]["disk_error"] = str(e)

        # Audit Each Channel
        for ch_id, display_name, handle in ACTIVE_CHANNELS:
            ch_telemetry = {
                "display_name": display_name,
                "handle": handle,
                "cookie_status": "UNKNOWN",
                "cookie_has_sessionid": False,
                "circuit_breaker_locked": False,
                "circuit_breaker_reason": "",
                "circuit_breaker_remaining_mins": 0,
                "duplicate_detected": False,
                "duplicate_details": "",
                "meta_token_status": "UNKNOWN",
                "gemini_api_status": "UNKNOWN",
                "gemini_latency_ms": 0,
                "ready_buffer_count": 0,
                "predicted_buffer_lifespan_hours": 0.0,
                "today_posts_count": 0,
                "last_post_time_ist": "None",
                "minutes_since_last_post": 9999
            }

            try:
                cfg = get_channel_config(ch_id)
                creds = cfg.get("credentials", {})
                ig_id = creds.get("instagram_account_id", "")
                page_token = creds.get("page_access_token", "")
                gemini_key = creds.get("gemini_api_key", "")
                db_path = cfg.get("runtime", {}).get("db_path", "")
                ws_dir = cfg.get("runtime", {}).get("workspace_dir", "")

                # 1. Instagram Playwright Cookie Authentication Check
                cookie_path = BASE_DIR / "cookies" / f"{ch_id}_cookies.txt"
                if not cookie_path.exists():
                    ch_telemetry["cookie_status"] = "FILE_NOT_FOUND"
                    ch_telemetry["cookie_has_sessionid"] = False
                else:
                    try:
                        content = cookie_path.read_text(encoding="utf-8", errors="ignore")
                        has_session = False
                        for line in content.splitlines():
                            if "sessionid" in line and not line.strip().startswith("#"):
                                parts = line.strip().split()
                                if len(parts) >= 2:
                                    has_session = True
                                    break
                        if has_session:
                            ch_telemetry["cookie_status"] = "ACTIVE_SESSION"
                            ch_telemetry["cookie_has_sessionid"] = True
                        else:
                            ch_telemetry["cookie_status"] = "MISSING_SESSIONID"
                            ch_telemetry["cookie_has_sessionid"] = False
                    except Exception as e_ck:
                        ch_telemetry["cookie_status"] = f"READ_ERR_{type(e_ck).__name__}"
                        ch_telemetry["cookie_has_sessionid"] = False

                # 2. Meta Iron Shield Circuit Breaker Status Check
                cb_file = BASE_DIR / "databases" / "circuit_breaker_locks.json"
                if cb_file.exists():
                    try:
                        with open(cb_file, "r", encoding="utf-8") as cbf:
                            locks = json.load(cbf)
                        lock_info = locks.get(ch_id)
                        if lock_info:
                            rem_sec = lock_info.get("unlock_epoch", 0) - time.time()
                            if rem_sec > 0:
                                ch_telemetry["circuit_breaker_locked"] = True
                                ch_telemetry["circuit_breaker_reason"] = lock_info.get("reason", "Action block cooldown")
                                ch_telemetry["circuit_breaker_remaining_mins"] = round(rem_sec / 60, 1)
                    except Exception:
                        pass

                # 3. Meta Graph API Ping & Latency Check
                if ig_id and page_token:
                    meta_url = f"https://graph.facebook.com/v21.0/{ig_id}?fields=username,media_count&access_token={page_token}"
                    t0 = time.time()
                    try:
                        req = urllib.request.Request(meta_url)
                        with urllib.request.urlopen(req, timeout=8) as resp:
                            if resp.status == 200:
                                ch_telemetry["meta_token_status"] = "ACTIVE_HEALTHY"
                            else:
                                ch_telemetry["meta_token_status"] = f"HTTP_{resp.status}"
                    except urllib.error.HTTPError as he:
                        ch_telemetry["meta_token_status"] = f"ERROR_{he.code}"
                    except Exception as e_meta:
                        ch_telemetry["meta_token_status"] = f"NET_ERR_{type(e_meta).__name__}"
                    ch_telemetry["meta_latency_ms"] = round((time.time() - t0) * 1000)

                # 4. Live Duplicate Reel Detection (Audit last 6 posts via Graph API)
                if ch_telemetry["meta_token_status"] == "ACTIVE_HEALTHY" and ig_id and page_token:
                    try:
                        media_url = f"https://graph.facebook.com/v21.0/{ig_id}/media?fields=id,caption,timestamp,permalink&limit=6&access_token={page_token}"
                        req = urllib.request.Request(media_url)
                        with urllib.request.urlopen(req, timeout=8) as m_resp:
                            if m_resp.status == 200:
                                m_data = json.loads(m_resp.read().decode('utf-8'))
                                items = m_data.get("data", [])
                                seen_hooks = {}
                                for item in items:
                                    cap = (item.get("caption") or "").strip().split("\n")[0][:45]
                                    ts_str = item.get("timestamp")
                                    # Only evaluate posts published within the last 24 hours
                                    is_recent = True
                                    if ts_str:
                                        try:
                                            from datetime import timezone
                                            p_dt = datetime.fromisoformat(ts_str.replace("+0000", "+00:00"))
                                            if (datetime.now(timezone.utc) - p_dt).total_seconds() > 86400:
                                                is_recent = False
                                        except Exception:
                                            pass
                                    if not is_recent:
                                        continue

                                    if cap and len(cap) > 10:
                                        if cap in seen_hooks:
                                            prev_item = seen_hooks[cap]
                                            ch_telemetry["duplicate_detected"] = True
                                            ch_telemetry["duplicate_details"] = f"Duplicate hook '{cap[:35]}...' (Post 1: {item.get('permalink')}, Post 2: {prev_item.get('permalink')})"
                                            break
                                        else:
                                            seen_hooks[cap] = item
                    except Exception:
                        pass

                # 5. Dedicated Gemini API Key Ping with Model Fallbacks
                if gemini_key:
                    t0 = time.time()
                    client = genai.Client(api_key=gemini_key)
                    gem_ok = False
                    for model_cand in ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-flash-latest"]:
                        try:
                            res = client.models.generate_content(
                                model=model_cand,
                                contents="1"
                            )
                            if res and res.text:
                                ch_telemetry["gemini_api_status"] = "ACTIVE_HEALTHY"
                                gem_ok = True
                                break
                        except Exception as e_cand:
                            err_str = str(e_cand)
                            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                                continue  # Try fallback model
                            else:
                                ch_telemetry["gemini_api_status"] = f"FAILED: {err_str[:60]}"
                                break
                    if not gem_ok and ch_telemetry["gemini_api_status"] == "UNKNOWN":
                        ch_telemetry["gemini_api_status"] = "QUOTA_EXHAUSTED_ALL_MODELS"
                    ch_telemetry["gemini_latency_ms"] = round((time.time() - t0) * 1000)

                # 6. Buffer & Queue Inventory (Burn rate calculation)
                q_dir = Path(ws_dir) / "tomorrow_reels"
                if q_dir.exists():
                    ready_vids = list(q_dir.glob("ready_*.mp4"))
                    ch_telemetry["ready_buffer_count"] = len(ready_vids)
                    # Each reel posts roughly every 30 minutes (0.5 hours)
                    ch_telemetry["predicted_buffer_lifespan_hours"] = round(len(ready_vids) * 0.5, 1)

                # 7. History Database Stats
                if os.path.exists(db_path):
                    conn = sqlite3.connect(db_path)
                    c = conn.cursor()
                    today_local = datetime.now().strftime("%Y-%m-%d")
                    c.execute("SELECT count(*) FROM processed_reels WHERE created_at LIKE ?", (f"{today_local}%",))
                    ch_telemetry["today_posts_count"] = c.fetchone()[0]
                    c.execute("SELECT created_at FROM processed_reels ORDER BY id DESC LIMIT 1")
                    last_row = c.fetchone()
                    conn.close()
                    if last_row and last_row[0]:
                        try:
                            last_dt = datetime.strptime(last_row[0], "%Y-%m-%d %H:%M:%S")
                            ch_telemetry["last_post_time_ist"] = last_dt.strftime("%I:%M %p")
                            diff_sec = max(0, (datetime.now() - last_dt).total_seconds())
                            ch_telemetry["minutes_since_last_post"] = round(diff_sec / 60, 1)
                        except:
                            pass

            except Exception as e_ch:
                ch_telemetry["audit_error"] = str(e_ch)

            telemetry["channels"][ch_id] = ch_telemetry

        # 5. Scan recent dispatcher logs for anomalies
        task_logs = list(Path(BASE_DIR).glob(".gemini/antigravity/brain/*/tasks/task-*.log"))
        if not task_logs:
            # Fallback search in task folder
            task_logs = sorted(Path("C:/Users/DHEERAJ/.gemini/antigravity/brain").glob("*/.system_generated/tasks/task-*.log"), key=os.path.getmtime, reverse=True)

        if task_logs:
            try:
                latest_log = task_logs[0]
                with open(latest_log, "r", encoding="utf-8", errors="ignore") as lf:
                    lines = lf.readlines()[-60:]
                for l in lines:
                    if any(err_word in l for err_word in ["REJECTED", "ERROR", "Failed", "Exception", "SSL", "Timeout"]):
                        telemetry["recent_log_anomalies"].append(l.strip()[:100])
            except:
                pass

        return telemetry

    # ==========================================
    # 2. GEMINI AI PREDICTIVE REASONING ENGINE
    # ==========================================
    def run_ai_predictive_audit(self, telemetry):
        """Passes full telemetry to Gemini AI for SRE analysis, prediction, and scoring."""
        print("🧠 [Sentinel AI] Running Gemini AI predictive reasoning & diagnostic model...")
        
        system_prompt = """You are Sentinel AI — the autonomous Chief Site Reliability Engineer (SRE) and Predictive Architect for an enterprise 6-channel automated Instagram media company.

Your job is to perform a deep forensic analysis of the live system telemetry, identify hidden risks, PREDICT what will fail or bottleneck in the next 1 to 12 hours, calculate the overall Health Score (0-100), and write a razor-sharp executive audit report in engaging Hinglish.

CRITICAL PREDICTIVE AUDIT DIRECTIVES:
1. OVERALL SYSTEM HEALTH SCORE:
   - Calculate an exact score out of 100 based on:
     * Meta API status (25 pts)
     * Gemini API keys validity (25 pts)
     * Ready Buffer lifespan & depletion rate (25 pts)
     * Dispatcher process & posting pacing (25 pts)
   - Assign a Status: 🟢 STABLE & OPTIMAL (85-100) | 🟡 CAUTION NEEDED (60-84) | 🔴 CRITICAL INTERVENTION (0-59)

2. 🔮 PREDICTIVE RISK FORECAST (LOOK AHEAD 1-12 HOURS):
   - Exactly identify which channel's buffer will run out first and in how many hours/minutes.
   - Predict if any channel is lagging behind its 30-reels/day target (currently running 7:00 AM - 10:00 PM).
   - Check if any Gemini API key latency is abnormal or failing.
   - Forecast potential Meta API rate limits or spam traps.

3. 🔍 LOG ANOMALIES & SENSING:
   - Analyze recent log warnings (e.g. non-Hindi audio rejections, timeouts, fallbacks).
   - Tell what it means in practical terms.

4. 🛠️ PRIORITIZED ACTIONS / RECOMMENDATIONS:
   - Bulleted, actionable steps for the operator or autonomous systems (e.g. replenish buffer for channel X, monitor key Y).

5. CHANNEL-BY-CHANNEL METRICS SNAPSHOT:
   - Concise bullet list for all 6 channels: Name, Posted Today / 30, Buffer Count, Token & Gemini Status.

FORMATTING REQUIREMENTS:
- Write in ultra-clean, professional, engaging Hinglish with emojis.
- Perfect for reading on a mobile Telegram screen (bold headers, clean bullet points, no giant unformatted code blocks).
"""

        primary_key = os.environ.get("STARTUP_GEMINI_KEY") or os.environ.get("GEMINI_API_KEY", "")
        client = genai.Client(api_key=primary_key)

        prompt = f"""
LIVE SYSTEM TELEMETRY SNAPSHOT ({telemetry['timestamp_ist']}):
```json
{json.dumps(telemetry, indent=2)}
```

Generate the complete Predictive SRE Health Audit Report now.
"""

        try:
            response = client.models.generate_content(
                model="gemini-3.1-flash-lite",
                contents=[system_prompt, prompt]
            )
            report_text = response.text.strip()
            return report_text
        except Exception as e:
            fallback_report = f"""
🚨 <b>[SENTINEL AI FALLBACK DIAGNOSTIC]</b>
<b>Time:</b> {telemetry['timestamp_ist']}
<b>Dispatcher Active:</b> {telemetry['dispatcher_active']}
<b>Disk Free:</b> {telemetry['system'].get('disk_free_gb')} GB

⚠️ <i>AI Reasoning Engine encountered an error: {e}</i>
<b>Raw Status:</b>
- Channels active: {len(telemetry['channels'])}
- Processed: Telemetry collected successfully.
"""
            return fallback_report

    # ==========================================
    # 3. AUTONOMOUS SELF-HEALING REMEDIATION
    # ==========================================
    def execute_auto_remediation(self, telemetry):
        """
        Autonomous Self-Healing:
        Takes immediate corrective action whenever anomalies or bottlenecks are detected:
        1. Revives Dispatcher if it stopped or crashed.
        2. Auto-prebakes fresh reels if any channel's ready buffer drops below MIN_BUFFER_THRESHOLD (< 6).
        3. Sends real-time action notifications to Telegram.
        """
        remediations = []
        print("🛠️ [Sentinel AI] Evaluating Auto-Remediation conditions...")

        # 1. Dispatcher Auto-Revival
        if not telemetry.get("dispatcher_active"):
            print("🚨 [Sentinel Self-Heal] Dispatcher is DOWN! Auto-reviving dispatcher daemon...")
            try:
                import subprocess
                cmd = [sys.executable, str(BASE_DIR / "run_all_4channels_tomorrow_dispatcher.py")]
                proc = subprocess.Popen(cmd, cwd=str(BASE_DIR), creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == 'win32' else 0)
                action_info = {
                    "action": "restart_dispatcher",
                    "pid": proc.pid,
                    "detail": "Restarted dead dispatcher daemon process",
                    "time": self._get_ist_time()
                }
                remediations.append(action_info)
                print(f"✅ [Sentinel Self-Heal] Dispatcher revived! New PID: {proc.pid}")
            except Exception as e_disp:
                print(f"Error reviving dispatcher: {e_disp}")
                telemetry["dispatcher_restart_failed"] = str(e_disp)

        # 2. Buffer Auto-Replenishment (Threshold: < 4 reels)
        # Active ONLY during Daytime Posting Window (07:00 AM - 10:15 PM IST).
        # Nighttime (10:15 PM - 07:00 AM IST) is dedicated to Phase 1 Mega Hunt & Phase 2 Night Render.
        now_dt = datetime.now()
        is_daytime = (7 <= now_dt.hour < 22) or (now_dt.hour == 22 and now_dt.minute <= 15)
        MIN_SAFE_BUFFER = 4
        if is_daytime:
            for ch_id, ch_data in telemetry.get("channels", {}).items():
                buf_count = ch_data.get("ready_buffer_count", 0)
                ch_name = ch_data.get("display_name", ch_id)
                if buf_count < MIN_SAFE_BUFFER:
                    needed = MIN_SAFE_BUFFER - buf_count + 2  # Pre-bake up to safe level
                    print(f"⚡ [Sentinel Self-Heal] Deficit detected for [{ch_name}] (Buffer: {buf_count}). Auto-baking {needed} reels...")
                    try:
                        from prebake_autopilot_channels import prebake_channel_reels
                        baked_res = prebake_channel_reels(ch_id, count=needed)
                        if not baked_res:
                            print(f"⚠️ [Sentinel Self-Heal] Auto-bake yielded 0 reels for {ch_name} (candidates rejected or pool empty).")
                            telemetry.setdefault("auto_bake_failures", {})[ch_id] = "All candidate reels rejected by filters or pool exhausted"
                        else:
                            action_info = {
                                "action": "refill_buffer",
                                "channel": ch_id,
                                "reels_baked": len(baked_res),
                                "previous_buffer": buf_count,
                                "time": self._get_ist_time()
                            }
                            remediations.append(action_info)
                            print(f"✅ [Sentinel Self-Heal] Successfully replenished buffer for {ch_name}!")
                    except Exception as e_bake:
                        print(f"Error auto-baking buffer for {ch_id}: {e_bake}")
                        telemetry.setdefault("auto_bake_failures", {})[ch_id] = str(e_bake)
        else:
            print("🌙 [Sentinel AI] Night Window Active (10:15 PM - 07:00 AM IST). Buffer replenishment reserved for 02:30 AM Night Render Pipeline.")

        return remediations

    def save_live_state(self, telemetry, ai_report, remediations):
        """Saves machine-readable live state for Antigravity AI Agent and external systems."""
        state_file = BASE_DIR / "databases" / "sentinel_live_state.json"
        state_data = {
            "last_updated_ist": self._get_ist_time(),
            "dispatcher_active": telemetry.get("dispatcher_active", False),
            "system_disk_free_gb": telemetry.get("system", {}).get("disk_free_gb", 0),
            "recent_log_anomalies": telemetry.get("recent_log_anomalies", []),
            "channels": telemetry.get("channels", {}),
            "latest_remediations": remediations,
            "latest_audit_summary": ai_report[:600] if ai_report else ""
        }
        try:
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state_data, f, indent=2)
            print("💾 [Sentinel AI] Machine-readable live state saved to databases/sentinel_live_state.json")
        except Exception as e:
            print(f"Error saving live state: {e}")

    def detect_critical_blockers(self, telemetry, remediations):
        """
        Filters for TRUE issues that require Antigravity / human code intervention.
        If everything is healthy or auto-healing succeeded, returns empty list [].
        """
        blockers = []

        # 1. Dispatcher Failure
        if not telemetry.get("dispatcher_active"):
            blockers.append({
                "key": "DISPATCHER_DOWN",
                "title": "Posting Dispatcher Daemon is Inactive",
                "detail": "run_all_4channels_tomorrow_dispatcher.py stopped running.",
                "action": "Open Antigravity and start dispatcher: python run_all_4channels_tomorrow_dispatcher.py"
            })

        # 2. Channel Blockers (Meta token dead, Gemini API broken, Cookies missing, Circuit Breaker, or zero buffer starvation)
        for ch_id, ch_data in telemetry.get("channels", {}).items():
            ch_name = ch_data.get("display_name", ch_id)
            meta_st = ch_data.get("meta_token_status", "")
            gemini_st = ch_data.get("gemini_api_status", "")
            buf_count = ch_data.get("ready_buffer_count", 0)
            cookie_st = ch_data.get("cookie_status", "")

            # A. Playwright Cookie Auth Failure
            if cookie_st != "ACTIVE_SESSION":
                blockers.append({
                    "key": f"COOKIE_AUTH_{ch_id}",
                    "title": f"Instagram Cookie Auth Issue on {ch_name}",
                    "detail": f"Status: {cookie_st}. Playwright DM scraper and browser actions will fail.",
                    "action": f"Export fresh cookies with active sessionid from Chrome to cookies/{ch_id}_cookies.txt"
                })

            # B. Meta Iron Shield Circuit Breaker Active Lockdown
            if ch_data.get("circuit_breaker_locked"):
                blockers.append({
                    "key": f"CIRCUIT_LOCKED_{ch_id}",
                    "title": f"Emergency Circuit Breaker Lockdown: {ch_name}",
                    "detail": f"Channel locked for {ch_data.get('circuit_breaker_remaining_mins')} more mins. Reason: {ch_data.get('circuit_breaker_reason')}",
                    "action": f"Wait for cooldown or inspect databases/circuit_breaker_locks.json."
                })

            # C. Live Duplicate Reel Detected on Instagram Feed
            if ch_data.get("duplicate_detected"):
                blockers.append({
                    "key": f"LIVE_DUPLICATE_{ch_id}",
                    "title": f"Live Duplicate Reel Detected on {ch_name}",
                    "detail": ch_data.get("duplicate_details", "Recent posts share identical hooks."),
                    "action": "Delete the duplicate reel from the Instagram mobile app."
                })

            # D. Meta Token Expired / Error
            if meta_st.startswith("ERROR_") or meta_st.startswith("HTTP_"):
                blockers.append({
                    "key": f"META_AUTH_{ch_id}",
                    "title": f"Meta Graph API Token Failed for {ch_name}",
                    "detail": f"Status: {meta_st} (Access Token invalid or expired).",
                    "action": f"Generate fresh token and update configs/{ch_id}.json in Antigravity."
                })

            # E. Gemini API Key Failed
            if gemini_st.startswith("FAILED:") or gemini_st == "QUOTA_EXHAUSTED_ALL_MODELS":
                blockers.append({
                    "key": f"GEMINI_KEY_{ch_id}",
                    "title": f"Gemini API Key Error on {ch_name}",
                    "detail": f"Status: {gemini_st[:80]}",
                    "action": f"Check or rotate Gemini API Key in configs/{ch_id}.json or .env."
                })

            # F. Buffer Starvation (0 reels and auto-bake failed)
            if buf_count == 0:
                blockers.append({
                    "key": f"BUFFER_EMPTY_{ch_id}",
                    "title": f"Zero Ready Buffer for {ch_name}",
                    "detail": "Buffer is 0 reels. No reels available for scheduled dispatch.",
                    "action": f"Run 'python prebake_autopilot_channels.py {ch_id} 5' or hunt fresh reels in Antigravity."
                })

            # G. Schedule Lag Blocker: Expected slots vs actual posts
            today_count = ch_data.get("today_posts_count", 0)
            mins_since = ch_data.get("minutes_since_last_post", 0)
            now_ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
            if 7 <= now_ist.hour < 22:
                elapsed_min = max(0, (now_ist.hour * 60 + now_ist.minute) - (7 * 60))
                expected_slots = min(30, max(1, int(elapsed_min / 31.5) + 1))
                lag = expected_slots - today_count
                if lag >= 2 and mins_since > 40:
                    blockers.append({
                        "key": f"SCHEDULE_LAG_{ch_id}",
                        "title": f"Schedule Lag Alert: {ch_name} is behind by {lag} posts!",
                        "detail": f"Expected ~{expected_slots} posts by now, but only {today_count} posted. Last post was {mins_since:.0f} mins ago.",
                        "action": f"Check candidates or filters: run 'python prebake_autopilot_channels.py {ch_id} 5' in Antigravity."
                    })

        # 3. Disk Space Critical (< 3 GB)
        disk_free = telemetry.get("system", {}).get("disk_free_gb", 100)
        if isinstance(disk_free, (int, float)) and disk_free < 3.0:
            blockers.append({
                "key": "DISK_LOW",
                "title": "Low Disk Space Alert",
                "detail": f"Only {disk_free} GB free space remaining on C: drive.",
                "action": "Clean up raw video files in C:/reel_cache."
            })

        # 4. Auto-Bake Failure Alert (Candidates rejected or pool dry)
        for ch_id, fail_reason in telemetry.get("auto_bake_failures", {}).items():
            cfg = get_channel_config(ch_id)
            ch_name = cfg.get("display_name", ch_id)
            blockers.append({
                "key": f"BAKE_FAILED_{ch_id}",
                "title": f"Auto-Bake Sourcing Alert for {ch_name}",
                "detail": f"Reason: {fail_reason}. Buffer could not be replenished automatically.",
                "action": f"Adjust comment/niche filters or hunt fresh reels for {ch_name} in Antigravity."
            })

        return blockers

    # ==========================================
    # 4. DISPATCH, REPORTING & WATCHDOG
    # ==========================================
    def execute_audit(self, notify_telegram=True, auto_heal=True):
        """Full end-to-end execution: Collect Telemetry -> Auto-Remediate -> Run AI Diagnosis -> Send to Telegram."""
        telemetry = self.collect_telemetry()
        remediations = []
        if auto_heal:
            remediations = self.execute_auto_remediation(telemetry)
            # Re-collect channel buffer counts if remediation modified them
            if remediations:
                telemetry = self.collect_telemetry()

        ai_report = self.run_ai_predictive_audit(telemetry)
        self.save_live_state(telemetry, ai_report, remediations)

        # 1. Print to console
        print("\n" + "=" * 65)
        print("🤖 SENTINEL AI EXECUTIVE AUDIT REPORT")
        print("=" * 65)
        print(ai_report)
        print("=" * 65 + "\n")

        # 2. Persist audit to history
        try:
            with open(self.audit_log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "timestamp": telemetry["timestamp_ist"],
                    "telemetry": telemetry,
                    "remediations": remediations,
                    "report_summary": ai_report[:300]
                }) + "\n")
        except:
            pass

        # 3. Check for critical blockers requiring human / Antigravity intervention
        blockers = self.detect_critical_blockers(telemetry, remediations)

        # STRICT SILENCE RULE:
        # Alert to Telegram ONLY if there is an actual problem requiring Antigravity attention!
        if blockers and self.hub and notify_telegram:
            now_epoch = time.time()
            # Send alert only if not alerted for this key within the last 2 hours (7200s)
            new_blockers = []
            for b in blockers:
                last_time = self.last_blocker_alerts.get(b["key"], 0)
                if now_epoch - last_time > 7200:
                    new_blockers.append(b)
                    self.last_blocker_alerts[b["key"]] = now_epoch

            if new_blockers:
                print(f"🚨 [Sentinel AI] {len(new_blockers)} CRITICAL ISSUE(S) REQUIRE ANTIGRAVITY ATTENTION! Alerting Telegram...")
                alert_lines = [
                    "🚨 <b>[ANTIGRAVITY ACTION REQUIRED]</b>",
                    f"<i>Time: {telemetry['timestamp_ist']}</i>\n",
                    f"<b>Sentinel AI detected {len(new_blockers)} issue(s) needing your code/config intervention:</b>\n"
                ]
                for b in new_blockers:
                    alert_lines.append(f"⚠️ <b>{b['title']}</b>")
                    alert_lines.append(f"  • Detail: <code>{b['detail']}</code>")
                    alert_lines.append(f"  • Fix in Antigravity: {b['action']}\n")

                alert_lines.append("<i>Check status anytime without tokens: run <code>python status.py</code></i>")
                msg_text = "\n".join(alert_lines)
                try:
                    self.hub.send_message(msg_text, parse_mode="HTML")
                    print("✅ Urgent alert dispatched to Telegram!")
                except Exception as e_alert:
                    print(f"Error sending Telegram alert: {e_alert}")
            else:
                print("ℹ️ [Sentinel AI] Critical blockers present but already alerted recently (backoff active).")
        else:
            print("🟢 [Sentinel AI] System running normally. Zero alerts sent to Telegram (Silent Mode active).")

        return ai_report

    def run_continuous_watchdog(self, interval_seconds=900):
        """
        Standing Autonomous Sentinel Daemon:
        Runs every `interval_seconds` (default: 15 minutes / 900s).
        Continuously senses health, heals deficits, and reports status.
        """
        print("========================================================")
        print("🛡️ SENTINEL AI CONTINUOUS SRE WATCHDOG STARTED")
        print(f"Interval: Every {interval_seconds // 60} minutes")
        print("Capabilities: Telemetry Sensing + Auto-Healing + Predictive Audits + Cookie & Breaker Guard")
        print("========================================================\n")

        # Announce startup to Telegram
        try:
            self.hub.send_message(
                "🛡️ <b>[SENTINEL AI WATCHDOG ONLINE]</b>\n\n"
                "24x7 autonomous supervisor is now actively guarding your 6-channel fleet:\n"
                "• Automatic crash recovery: ON\n"
                "• Instagram session cookie validation: ON\n"
                "• Meta Iron Shield & duplicate post guard: ON\n"
                "• Instant Telegram alert on errors: ON\n"
                f"⏰ <i>Started: {self._get_ist_time()}</i>",
                parse_mode="HTML"
            )
        except Exception:
            pass

        cycle = 0
        while True:
            cycle += 1
            print(f"\n--- [Sentinel Watchdog Cycle #{cycle} @ {self._get_ist_time()}] ---")
            try:
                self.execute_audit(notify_telegram=True, auto_heal=True)
            except Exception as e:
                print(f"⚠️ Error during Sentinel cycle #{cycle}: {e}")
                try:
                    import traceback
                    tb = traceback.format_exc()[:400]
                    self.hub.send_message(
                        f"🚨 <b>[SENTINEL WATCHDOG ERROR]</b>\n"
                        f"Cycle #{cycle} encountered an exception:\n"
                        f"<code>{str(e)[:150]}</code>\n"
                        f"<pre>{tb}</pre>",
                        parse_mode="HTML"
                    )
                except Exception:
                    pass

            print(f"⏳ Sleeping {interval_seconds // 60}m until next Sentinel audit cycle...")
            time.sleep(interval_seconds)

if __name__ == '__main__':
    daemon_mode = "--daemon" in sys.argv
    skip_telegram = "--no-telegram" in sys.argv
    no_heal = "--no-heal" in sys.argv

    sentinel = SentinelBot()
    if daemon_mode:
        sentinel.run_continuous_watchdog(interval_seconds=900)
    else:
        sentinel.execute_audit(notify_telegram=not skip_telegram, auto_heal=not no_heal)
