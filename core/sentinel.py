"""
core/sentinel.py
================
Autonomous Sentinel & Real-Time Alert Engine for Instagram Reel Automation.

Pushes INSTANT, rich HTML-formatted Telegram alerts directly to the Admin chat:
- 🚨 CRITICAL: Script crashes, Meta API permission failures, duplicate posting attempts.
- ⚠️ WARNING: Schedule lag (>30m deficit), queue depletion, niche/compliance rejections, FFmpeg errors.
- 📊 PROGRESS: Hourly heartbeats and daily target status across all channels.

Features:
- Smart de-duplication: Suppresses spamming identical alerts repeatedly (throttles to once every 30-60 min).
- Safe fallback: Alerting failures never crash the main publishing pipeline.
"""

import os
import sys
import time
import json
import traceback
import requests
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent

def _load_admin_creds():
    master_path = BASE_DIR / "configs" / "master_config.json"
    bot_token = "8149202459:AAGRZBE4uZY7UXUV4HySazIuc-M5V2hHK8A"
    chat_id = "711598335"
    if master_path.exists():
        try:
            with open(master_path, "r", encoding="utf-8") as f:
                d = json.load(f)
                bot_token = d.get("master_bot_token", bot_token)
                chat_id = d.get("admin_chat_id", chat_id)
        except Exception:
            pass
    return bot_token, str(chat_id)

_BOT_TOKEN, _ADMIN_CHAT = _load_admin_creds()
_ALERT_THROTTLE = {}

def send_telegram_alert(text, priority="HIGH"):
    """
    Sends an alert message to Admin Telegram chat.
    Safe: Never raises exceptions to caller.
    """
    if not _BOT_TOKEN or not _ADMIN_CHAT:
        print(f"[Sentinel Notice] Admin Telegram not configured. Message: {text[:80]}")
        return False

    url = f"https://api.telegram.org/bot{_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": _ADMIN_CHAT,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url, json=payload, timeout=12)
        if r.status_code == 200:
            return True
        elif r.status_code == 400:
            # Fallback if HTML parsing fails
            payload.pop("parse_mode", None)
            r2 = requests.post(url, json=payload, timeout=12)
            return r2.status_code == 200
    except Exception as e:
        print(f"[Sentinel Error] Failed to send Telegram alert: {e}")
    return False

def _is_throttled(alert_key, cooldown_seconds=1800):
    now = time.time()
    last = _ALERT_THROTTLE.get(alert_key, 0)
    if now - last < cooldown_seconds:
        return True
    _ALERT_THROTTLE[alert_key] = now
    return False

# ==============================================================================
# 🚨 CRITICAL ALERTS
# ==============================================================================

def alert_crash(script_name, exception, context=""):
    """Fires when any pipeline code throws an unhandled exception."""
    key = f"crash_{script_name}_{type(exception).__name__}"
    if _is_throttled(key, cooldown_seconds=600):
        return

    tb = traceback.format_exc()
    if len(tb) > 700:
        tb = tb[:700] + "\n...[truncated]"

    msg = (
        f"🚨 <b>[PIPELINE CODE CRASH DETECTED]</b>\n\n"
        f"📁 <b>Script:</b> <code>{script_name}</code>\n"
        f"💥 <b>Error Type:</b> <code>{type(exception).__name__}</code>\n"
        f"📝 <b>Details:</b> <code>{str(exception)[:200]}</code>\n"
    )
    if context:
        msg += f"📍 <b>Context:</b> {context}\n"
    msg += f"\n🔍 <b>Traceback:</b>\n<pre>{tb}</pre>\n"
    msg += f"⏰ <i>Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
    send_telegram_alert(msg)

def alert_posting_failure(channel_id, display_name, slot_num, error_message, title=""):
    """Fires when Meta API or Telegram CDN fails to post a reel."""
    key = f"fail_{channel_id}_{slot_num}"
    if _is_throttled(key, cooldown_seconds=900):
        return

    msg = (
        f"🚨 <b>[POSTING FAILED] {display_name}</b>\n\n"
        f"🎯 <b>Slot:</b> #{slot_num}/30\n"
        f"🎬 <b>Title:</b> {title or 'Unknown'}\n"
        f"❌ <b>Meta API Error:</b>\n<code>{str(error_message)[:300]}</code>\n\n"
        f"💡 <b>Action Taken:</b> Reel will be safely re-queued. Video was NOT lost."
    )
    send_telegram_alert(msg)

def alert_duplicate_blocked(channel_id, display_name, shortcode, title, reason="Already in DB"):
    """Fires when a duplicate reel attempt is caught and blocked."""
    key = f"dup_{channel_id}_{shortcode}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    msg = (
        f"🛡️ <b>[DUPLICATE REEL BLOCKED] {display_name}</b>\n\n"
        f"🔗 <b>Shortcode:</b> <code>{shortcode}</code>\n"
        f"🎬 <b>Title:</b> {title}\n"
        f"🛑 <b>Reason:</b> {reason}\n\n"
        f"✅ <b>Sentinel Guard:</b> File was automatically moved to archive. ZERO duplicate was posted!"
    )
    send_telegram_alert(msg)

def alert_token_error(channel_id, display_name, error_details):
    """Fires when Meta Page Access Token is invalid or missing permissions."""
    key = f"token_{channel_id}"
    if _is_throttled(key, cooldown_seconds=3600):
        return

    msg = (
        f"🚨 <b>[META ACCESS TOKEN ERROR] {display_name}</b>\n\n"
        f"Channel: <code>{channel_id}</code>\n"
        f"Details: <code>{str(error_details)[:300]}</code>\n\n"
        f"⚠️ <b>Action Required:</b> Please generate a new Page Access Token with <code>instagram_basic, instagram_content_publish</code> permissions and update <code>configs/{channel_id}.json</code>."
    )
    send_telegram_alert(msg)

# ==============================================================================
# ⚠️ WARNING ALERTS
# ==============================================================================

def alert_schedule_lag(channel_id, display_name, posted_count, target_count, lag_minutes):
    """Fires when a channel is significantly behind its scheduled slots."""
    key = f"lag_{channel_id}_{target_count}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    deficit = target_count - posted_count
    msg = (
        f"⚠️ <b>[SCHEDULE DELAY NOTICE] {display_name}</b>\n\n"
        f"📊 <b>Progress:</b> {posted_count}/30 reels posted (Target by now: {target_count})\n"
        f"⏳ <b>Deficit:</b> {deficit} slots behind schedule\n"
        f"⏱️ <b>Last Posted:</b> {lag_minutes:.1f} minutes ago\n\n"
        f"🚀 <b>Auto-Heal:</b> Dispatcher prioritized this channel for immediate dispatch."
    )
    send_telegram_alert(msg)

def alert_queue_depleted(channel_id, display_name, slot_num):
    """Fires when a channel's tomorrow_reels buffer is completely empty."""
    key = f"empty_{channel_id}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    msg = (
        f"⚠️ <b>[QUEUE BUFFER EMPTY] {display_name}</b>\n\n"
        f"📦 <b>Status:</b> No pre-baked reels in <code>tomorrow_reels</code> for Slot #{slot_num}.\n"
        f"🔄 <b>Auto-Replenish:</b> Triggering 4-tier on-the-fly rendering pipeline now..."
    )
    send_telegram_alert(msg)

def alert_compliance_blocked(channel_id, display_name, shortcode, reason):
    """Fires when Iron Shield rejects a video due to scam or policy violations."""
    key = f"comp_{channel_id}_{shortcode}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    msg = (
        f"🛑 <b>[IRON SHIELD POLICY BLOCK] {display_name}</b>\n\n"
        f"🔗 <b>Reel:</b> <code>{shortcode}</code>\n"
        f"🚫 <b>Violation:</b> {reason}\n\n"
        f"🛡️ <b>Guard Action:</b> Candidate discarded safely to protect Instagram account from bans."
    )
    send_telegram_alert(msg)

def alert_niche_mismatch(channel_id, display_name, shortcode, detected_issue):
    """Fires when audio analysis detects wrong niche or non-Hindi content."""
    key = f"niche_{channel_id}_{shortcode}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    msg = (
        f"⚠️ <b>[NICHE / LANGUAGE GUARD] {display_name}</b>\n\n"
        f"🔗 <b>Reel:</b> <code>{shortcode}</code>\n"
        f"🚫 <b>Reason:</b> {detected_issue}\n\n"
        f"🔄 <b>Action:</b> Discarded. Hunting next candidate in niche."
    )
    send_telegram_alert(msg)

def alert_template_error(channel_id, display_name, error_details):
    """Fires when FFmpeg rendering or overlay generation fails."""
    key = f"template_{channel_id}"
    if _is_throttled(key, cooldown_seconds=1800):
        return

    msg = (
        f"⚠️ <b>[TEMPLATE RENDER ERROR] {display_name}</b>\n\n"
        f"❌ <b>Error:</b> <code>{str(error_details)[:250]}</code>\n"
        f"🔄 <b>Action:</b> Falling back to raw compliant rendering."
    )
    send_telegram_alert(msg)

# ==============================================================================
# 📊 HOURLY & HEARTBEAT REPORTS
# ==============================================================================

def send_hourly_progress_report(channel_data):
    """
    Sends an hourly summary of all channels.
    channel_data: list of dicts with keys {name, posted, target, status}
    """
    now_str = datetime.now().strftime("%I:%M %p")
    lines = [f"📊 <b>[HOURLY 7-CHANNEL DISPATCH REPORT - {now_str}]</b>\n"]
    total_posted = 0
    total_target = len(channel_data) * 30

    for ch in channel_data:
        name = ch["name"]
        posted = ch["posted"]
        target = ch.get("target", 30)
        total_posted += posted
        bar = "🟢" if posted >= target else ("🟡" if posted > 0 else "🔴")
        lines.append(f"{bar} <b>{name}:</b> {posted}/{target} posted")

    lines.append(f"\n📈 <b>Total Fleet Output:</b> {total_posted}/{total_target} Reels")
    lines.append(f"⏱️ <i>Single Daemon Active & Guarded by Sentinel.</i>")
    send_telegram_alert("\n".join(lines))
